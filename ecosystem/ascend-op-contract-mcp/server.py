"""ascend-op-contract-mcp - standalone stdio MCP server (pure Python standard library)."""
import hashlib
import json
import math
import re
import sys

SERVER_VERSION = "1.0.0"
TOOLS = [
  {
    "name": "list_operator_contracts",
    "description": "List summaries of all built-in operator contracts.",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "get_operator_contract",
    "description": "Get full contract for one operator key.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "op": {
          "type": "string"
        }
      },
      "required": [
        "op"
      ]
    }
  },
  {
    "name": "validate_operator_request",
    "description": "Check dtype/broadcast requirements against contract.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "op": {
          "type": "string"
        },
        "dtype": {
          "type": "string"
        },
        "broadcast": {
          "type": "boolean"
        },
        "allow_zero_divisor": {
          "type": "boolean"
        }
      },
      "required": [
        "op"
      ]
    }
  },
  {
    "name": "compare_operators",
    "description": "Compare arity, dtypes and broadcast support of two operators.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "op_a": {
          "type": "string"
        },
        "op_b": {
          "type": "string"
        }
      },
      "required": [
        "op_a",
        "op_b"
      ]
    }
  }
]


CONTRACTS = {
    "add": {"op": "Add", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["等形状逐元素相加最稳妥；广播需单独实现维度对齐与步长逻辑"],
            "ref_hint": "CANN samples / ops-nn elementwise add"},
    "sub": {"op": "Sub", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["不满足交换律：实现时保持 x - y 操作数顺序"],
            "ref_hint": "CANN elementwise sub"},
    "mul": {"op": "Mul", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["大数值相乘注意溢出，建议同时覆盖小量级与边界量级用例"],
            "ref_hint": "CANN elementwise mul"},
    "div": {"op": "Div", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["除数接近 0 时误差放大；精度测试需显式排除或单独标注零除策略"],
            "ref_hint": "CANN elementwise div"},
    "relu": {"op": "ReLU", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["x < 0 输出 0；测试需覆盖负值、0 附近和正值"],
             "ref_hint": "CANN activation relu"},
    "gelu": {"op": "GELU", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["需先确认精确 erf 版还是 tanh 近似版语义，两者差异远大于 fp32 容差"],
             "ref_hint": "CANN activation gelu"},
    "sigmoid": {"op": "Sigmoid", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
                "notes": ["极负输入 exp 可能下溢、极正输入易饱和，需覆盖 -20/-1/0/1/20 边界值"],
                "ref_hint": "CANN activation sigmoid"},
    "tanh": {"op": "Tanh", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["大绝对值趋于 ±1；分块裁剪过宽会导致大输入误差"],
             "ref_hint": "CANN activation tanh"},
    "abs": {"op": "Abs", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
            "notes": ["覆盖正负对称值与最小正规格化数附近值"],
            "ref_hint": "CANN elementwise abs"},
    "sqrt": {"op": "Sqrt", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["实数域要求 x >= 0；若测试允许 x < 0 需提前约定 NaN 处理策略"],
             "ref_hint": "CANN elementwise sqrt"}
}

def get_contract(op):
    k = str(op).strip().lower()
    if k not in CONTRACTS:
        raise ValueError("unsupported operator key; choose from: " + ", ".join(sorted(CONTRACTS)))
    d = dict(CONTRACTS[k])
    d["key"] = k
    return d

def validate_contract(op, dtype="fp32", broadcast=False, allow_zero_divisor=False):
    c = get_contract(op)
    dt = str(dtype).strip().lower()
    reasons = []
    ok = True
    if dt not in c["dtypes"]:
        ok = False
        reasons.append(f"dtype {dt} not in reference contract dtypes {c['dtypes']}")
    if broadcast and (c["arity"] == 1 or not c["supports_broadcast"]):
        ok = False
        reasons.append(f"{c['op']} reference contract does not include broadcast (unary op or restricted scope)")
    if broadcast and c["supports_broadcast"] and c["arity"] == 2:
        reasons.append("Broadcast requested: KernelSwarm elementwise baseline scope excludes broadcast; implement explicit broadcast-aware tiling instead.")
    if c["key"] == "div" and not allow_zero_divisor:
        reasons.append("Div test generator must exclude divisor near zero unless zero-division policy is explicitly specified.")
    return {"operator": c["op"], "contract_consistent": ok, "reasons": reasons, "contract": c}


def _dispatch(name, args):
    if name == "list_operator_contracts":
        items = [get_contract(k) for k in sorted(CONTRACTS.keys())]
        return {"count": len(items), "operators": [{"key": x["key"], "name": x["op"], "arity": x["arity"], "dtypes": x["dtypes"], "supports_broadcast": x["supports_broadcast"]} for x in items]}
    if name == "get_operator_contract":
        return get_contract(args.get("op", ""))
    if name == "validate_operator_request":
        return validate_contract(args.get("op", ""), args.get("dtype", "fp32"), bool(args.get("broadcast", False)), bool(args.get("allow_zero_divisor", False)))
    if name == "compare_operators":
        a = get_contract(args.get("op_a", ""))
        b = get_contract(args.get("op_b", ""))
        return {"a": a, "b": b, "same_arity": a["arity"] == b["arity"], "shared_dtypes": sorted(set(a["dtypes"]) & set(b["dtypes"]))}
    raise ValueError("unknown tool: " + str(name))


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
                    "serverInfo": {"name": "ascend-op-contract-mcp", "version": SERVER_VERSION},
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
