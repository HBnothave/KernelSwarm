"""ascend-c-lint-mcp - standalone stdio MCP server (pure Python standard library)."""
import hashlib
import json
import math
import re
import sys

SERVER_VERSION = "1.0.0"
TOOLS = [
  {
    "name": "scan_ascend_source",
    "description": "Run heuristic lint rules on Ascend C source text.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "source": {
          "type": "string"
        }
      },
      "required": [
        "source"
      ]
    }
  },
  {
    "name": "check_queue_pairs",
    "description": "Count EnQue/DeQue per queue variable in source text.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "source": {
          "type": "string"
        }
      },
      "required": [
        "source"
      ]
    }
  },
  {
    "name": "list_lint_rules",
    "description": "List supported lint rule ids, severities and titles.",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "estimate_tail_risk",
    "description": "Estimate tail non-alignment severity for elements and dtype_bytes.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "elements": {
          "type": "integer"
        },
        "dtype_bytes": {
          "type": "integer"
        }
      },
      "required": [
        "elements"
      ]
    }
  }
]


import re

LINT_RULES = [
    {"rule_id": "KS001", "severity": "warning", "title": "Non-padded DataCopy call"},
    {"rule_id": "KS002", "severity": "warning", "title": "Queue EnQue/DeQue count mismatch"},
    {"rule_id": "KS003", "severity": "info", "title": "SetValue inside loop performance hint"},
    {"rule_id": "KS004", "severity": "info", "title": "Half precision or explicit cast check"},
    {"rule_id": "KS005", "severity": "warning", "title": "Missing kernel_operator.h include"},
    {"rule_id": "KS006", "severity": "info", "title": "Sync event or pipe barrier review hint"}
]

def lint_source(code):
    """Static heuristic review of Ascend C source text; advisory only, never claims compilation."""
    if not isinstance(code, str) or len(code.strip()) < 10:
        raise ValueError("code must be a non-empty source snippet (>=10 chars)")
    lines = code.splitlines()
    findings = []
    if "kernel_operator.h" not in code:
        findings.append({"rule_id": "KS005", "severity": "warning", "line": 1,
                         "message": "未发现 #include \"kernel_operator.h\"，请确认 Ascend C 头文件引用完整。"})
    queues = {}
    for idx, ln in enumerate(lines, 1):
        code_part = ln.split("//", 1)[0]
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\.\s*(DataCopyPad|DataCopy|EnQue|DeQue)\s*\(", code_part):
            var, fn = m.group(1), m.group(2)
            if fn == "DataCopy":
                findings.append({"rule_id": "KS001", "severity": "warning", "line": idx,
                                 "message": "使用 DataCopy 而非 DataCopyPad；若元素数不满足 32B 对齐请改用 DataCopyPad 并处理尾块。"})
            elif fn in ("EnQue", "DeQue"):
                d = queues.setdefault(var, {"EnQue": 0, "DeQue": 0})
                d[fn] += 1
        if "SetValue" in code_part and ("for (" in code_part or "for(" in code_part):
            findings.append({"rule_id": "KS003", "severity": "info", "line": idx,
                             "message": "循环内直接 SetValue 单元素赋值性能较低，建议改用 Vector API 或批量搬运。"})
        if re.search(r"\b(half|fp16|static_cast\s*<\s*half|bfloat16)\b", code_part):
            findings.append({"rule_id": "KS004", "severity": "info", "line": idx,
                             "message": "涉及低精度类型或显式类型转换，请补充精度容差与溢出风险用例。"})
        if re.search(r"\b(SetFlag|WaitFlag|PipeBarrier|SyncAll)\b", code_part):
            findings.append({"rule_id": "KS006", "severity": "info", "line": idx,
                             "message": "包含同步/屏障原语，请人工复核配对与 TPipe 依赖关系，静态工具不验证时序正确性。"})
    for q, d in sorted(queues.items()):
        if d["EnQue"] != d["DeQue"]:
            findings.append({"rule_id": "KS002", "severity": "warning", "line": 0,
                             "message": f"队列 {q} 的 EnQue({d['EnQue']}) 与 DeQue({d['DeQue']}) 出现次数不一致（静态计数，需人工确认条件分支）。"})
    return {"findings": findings, "finding_count": len(findings), "lines": len(lines),
            "disclaimer": "Heuristic static lint for Ascend C text; does not compile or guarantee hardware correctness."}


def _dispatch(name, args):
    if name == "scan_ascend_source":
        return lint_source(args.get("source", ""))
    if name == "check_queue_pairs":
        src = args.get("source", "")
        if not src or len(src) > 500000:
            raise ValueError("source must be non-empty and <=500k chars")
        m = {}
        for x in re.finditer(r"\b([A-Za-z_]\w*)\s*\.\s*(EnQue|DeQue)\s*\(", src):
            d = m.setdefault(x.group(1), [0, 0])
            d[0 if x.group(2) == "EnQue" else 1] += 1
        return {"queues": [{"name": k, "enque": v[0], "deque": v[1], "equal_count": v[0] == v[1]} for k, v in sorted(m.items())]}
    if name == "list_lint_rules":
        return {"rules": LINT_RULES, "count": len(LINT_RULES)}
    if name == "estimate_tail_risk":
        n = int(args.get("elements", 0))
        db = int(args.get("dtype_bytes", 4))
        if n <= 0 or db <= 0:
            raise ValueError("elements and dtype_bytes must be positive")
        align_elems = max(1, 32 // db)
        rem = n % align_elems
        return {"elements": n, "align_elements": align_elems, "remainder_elements": rem, "risk_level": "low" if rem == 0 else ("high" if n < 4 * align_elems else "medium"), "advice": "DataCopy with 32B-aligned lengths is fine" if rem == 0 else "Use DataCopyPad for tail burst and pad tail elements"}


def _call_tool(name, args):
    out = _dispatch(name, args)
    if out is None:
        raise ValueError("unknown or unhandled tool: " + str(name))
    return out


def _reply(msg_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.buffer.write((json.dumps(msg, ensure_ascii=True) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def main():
    for raw in sys.stdin.buffer:
        raw = raw.decode("utf-8", "replace").strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(req, dict):
            continue
        method = req.get("method", "")
        has_id = "id" in req and req.get("id") is not None
        msg_id = req.get("id")
        if method.startswith("notifications/"):
            continue
        try:
            if method == "initialize":
                params = req.get("params") or {}
                proto = params.get("protocolVersion", "2024-11-05")
                _reply(msg_id, {
                    "protocolVersion": proto,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "ascend-c-lint-mcp", "version": SERVER_VERSION},
                })
            elif method == "ping":
                _reply(msg_id, {})
            elif method == "tools/list":
                _reply(msg_id, {"tools": TOOLS})
            elif method == "tools/call":
                params = req.get("params") or {}
                try:
                    payload = _call_tool(params.get("name", ""), params.get("arguments") or {})
                    _reply(msg_id, {
                        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                        "isError": False,
                    })
                except Exception as exc:
                    _reply(msg_id, {
                        "content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}],
                        "isError": True,
                    })
            elif has_id:
                _reply(msg_id, error={"code": -32601, "message": f"Method not found: {method}"})
        except BrokenPipeError:
            break
        except Exception as exc:
            if has_id:
                _reply(msg_id, error={"code": -32603, "message": str(exc)})


if __name__ == "__main__":
    main()
