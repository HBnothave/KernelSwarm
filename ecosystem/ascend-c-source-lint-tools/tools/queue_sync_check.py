"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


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



class AscendCQueueSyncTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="ascendc_queue_sync_check", name="ascendc_queue_sync_check", description='解析源码中每个队列变量的 EnQue/DeQue 出现次数以及 TQue 模板深度、SetFlag/WaitFlag/PipeBarrier 等同步调用位置，给出队列计数失衡与同步复核清单。', input_params={"type": "object", "properties": {"source": {"type": "string", "description": "Ascend C kernel 源码文本"}}, "required": ["source"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            src = str(args.get("source", ""))
            if len(src.strip()) < 10:
                raise ValueError("source must be non-empty Ascend C code")
            qmap = {}
            for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\.\s*(EnQue|DeQue)\s*\(", src):
                d = qmap.setdefault(m.group(1), {"EnQue": 0, "DeQue": 0})
                d[m.group(2)] += 1
            queues = [{"queue": k, **v, "balanced_in_static_count": v["EnQue"] == v["DeQue"]} for k, v in sorted(qmap.items())]
            syncs = [{"line": i, "text": ln.strip()[:120]} for i, ln in enumerate(src.splitlines(), 1) if re.search(r"\b(SetFlag|WaitFlag|PipeBarrier|SyncAll)\b", ln)]
            tques = re.findall(r"TPipe|TQ?ue<[^>]+>", src)
            out = {"queues": queues, "unbalanced_queues": [q["queue"] for q in queues if not q["balanced_in_static_count"]], "sync_primitive_lines": syncs, "pipe_or_queue_declarations": len(tques), "note": "Static occurrence counts only; verify branches and cross-pipe handshakes manually."}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

