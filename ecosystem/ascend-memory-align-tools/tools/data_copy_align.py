"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


import math

def align_values(n, align=32):
    v = int(n)
    a = int(align)
    if v < 0 or a <= 0:
        raise ValueError("n must be >=0 and align >0")
    aligned = ((v + a - 1) // a) * a
    return {"input": v, "align": a, "aligned": aligned, "padding": aligned - v, "is_aligned": v % a == 0}

def copy_pad_params(elements, dtype_bytes=4, align_bytes=32):
    n = int(elements)
    db = int(dtype_bytes)
    ab = int(align_bytes)
    if n <= 0 or db <= 0 or ab <= 0:
        raise ValueError("elements, dtype_bytes, align_bytes must be positive")
    align_elems = max(1, ab // db)
    aligned_elems = ((n + align_elems - 1) // align_elems) * align_elems
    burst_len_bytes = aligned_elems * db
    tail = n % align_elems
    pad = (align_elems - tail) % align_elems
    blocks = int(math.ceil(burst_len_bytes / 32.0))
    return {
        "elements": n,
        "dtype_bytes": db,
        "align_bytes": ab,
        "align_elements": align_elems,
        "aligned_elements": aligned_elems,
        "pad_elements": pad,
        "copy_pad": {"blockCount": blocks, "blockLenBytes": burst_len_bytes - 32 * max(0, blocks - 1) if blocks > 1 else burst_len_bytes, "burstLenBlocks": blocks},
        "data_copy_hint": "Prefer DataCopyPad when elements are not multiples of align_elements; avoid reading/writing out of bounds.",
        "scope": "Parameter arithmetic for planning only; verify against target SoC CANN DataCopyPad docs."
    }



class DataCopyAlignTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="data_copy_align_calc", name="data_copy_align_calc", description='根据搬运元素数、dtype 字节数和 32B 对齐要求计算对齐元素数、补齐元素数、DataCopyPad burst/block 参数提示与对齐风险说明。', input_params={"type": "object", "properties": {"elements": {"type": "integer", "description": "单次搬运有效元素数，正整数"}, "dtype_bytes": {"type": "integer", "description": "元素字节数，默认 4", "default": 4}, "align_bytes": {"type": "integer", "description": "对齐字节数，默认 32", "default": 32}}, "required": ["elements"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            n = args.get("elements")
            if n is None:
                raise ValueError("elements is required")
            out = {"align_plan": copy_pad_params(n, args.get("dtype_bytes", 4), args.get("align_bytes", 32))}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

