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


import argparse
import json
import pathlib
import sys

def audit(source, origin):
    lint = lint_source(source)
    by_sev = {"warning": 0, "info": 0}
    for f in lint["findings"]:
        by_sev[f["severity"]] = by_sev.get(f["severity"], 0) + 1
    has_enque = ".EnQue(" in source
    has_deque = ".DeQue(" in source
    manual = [
        {"topic": "TQue 生产者消费者配对", "required": has_enque and has_deque, "note": "确认 EnQue/DeQue 与 AllocTensor/FreeTensor 在分支两侧配对，无死等风险。"},
        {"topic": "多核切分边界", "required": "GetBlockIdx" in source or "block_idx" in source or "blockNum" in source, "note": "核对 GetBlockIdx 偏移计算与尾核剩余元素边界，防越界访存。"},
        {"topic": "Tiling 参数一致性", "required": "Tiling" in source or "tiling" in source, "note": "确认 host 侧 Tiling 下发字段与 kernel 侧读取字段类型/对齐一致。"},
    ]
    score = max(0, 100 - by_sev.get("warning", 0) * 15 - by_sev.get("info", 0) * 2)
    return {"origin": origin, "review_score_static": score, "lint": lint, "severity_summary": by_sev, "manual_review_checklist": manual}

def main():
    p = argparse.ArgumentParser(description="Static source review helper for Ascend C kernels.")
    p.add_argument("--source", default=None, help="Source code string")
    p.add_argument("--file", default=None, help="Path to Ascend C source file")
    a = p.parse_args()
    try:
        if a.file:
            fp = pathlib.Path(a.file)
            if not fp.is_file():
                raise ValueError(f"source file not found: {a.file}")
            txt = fp.read_text(encoding="utf-8", errors="replace")
            origin = str(fp)
        elif a.source:
            txt = a.source
            origin = "inline"
        else:
            txt = '#include "kernel_operator.h"\nextern "C" __global__ __aicore__ void add_kernel(GM_ADDR x, GM_ADDR y, GM_ADDR z, uint32_t n){\n  TPipe pipe; TQue<QuePosition::VECIN, 1> qin; TQue<QuePosition::VECOUT, 1> qout;\n  LocalTensor<float> tx = qin.AllocTensor<float>();\n  DataCopy(tx, tx, n);\n  qin.EnQue(tx);\n}\n'
            origin = "built-in-demo"
        out = audit(txt, origin)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
