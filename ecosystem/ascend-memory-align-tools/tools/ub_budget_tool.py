"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


import math

def ub_budget(tile_elements, dtype_bytes=4, tensor_count=3, ub_kb=192, buffers=2, align_bytes=32):
    """Compute static UB occupancy for elementwise pipelines (aligned bursts)."""
    tile = int(tile_elements)
    db = int(dtype_bytes)
    tc = int(tensor_count)
    ub_b = float(ub_kb) * 1024.0
    buf = int(buffers)
    if tile <= 0 or db <= 0 or tc <= 0 or ub_b <= 0 or buf < 1 or buf > 4:
        raise ValueError("tile_elements/dtype_bytes/tensor_count/ub_kb must be >0; buffers in 1..4")
    if align_bytes not in (32, 64, 128, 256, 512):
        raise ValueError("align_bytes must be one of 32/64/128/256/512")
    raw_per_tensor = tile * db * buf
    aligned_per_tensor = int(math.ceil(raw_per_tensor / align_bytes) * align_bytes)
    total_bytes = aligned_per_tensor * tc
    limit_bytes = int(ub_b)
    max_total_aligned_per_tensor = limit_bytes // tc
    max_raw = (max_total_aligned_per_tensor // align_bytes) * align_bytes // (db * buf)
    return {
        "tile_elements": tile,
        "dtype_bytes": db,
        "tensor_count": tc,
        "buffers": buf,
        "align_bytes": align_bytes,
        "per_tensor_raw_bytes": raw_per_tensor,
        "per_tensor_aligned_bytes": aligned_per_tensor,
        "total_ub_bytes": total_bytes,
        "ub_limit_bytes": limit_bytes,
        "ub_limit_kb": float(ub_kb),
        "usage_ratio": round(total_bytes / ub_b, 6),
        "fits": total_bytes <= limit_bytes,
        "margin_bytes": int(limit_bytes - total_bytes),
        "suggested_tile_max_under_ub": max(1, int(max_raw)),
        "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
    }



class UbBudgetTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="ub_budget_calc", name="ub_budget_calc", description='输入 tile 元素数、数据类型字节数、驻留张量缓冲份数、UB 可用 KB 与缓冲倍数，计算 32B 对齐后总占用、占用率、余量与 UB 容量上限内最大 tile。仅做静态容量算术。', input_params={"type": "object", "properties": {"tile_elements": {"type": "integer", "description": "单 tile 元素数，正整数"}, "dtype_bytes": {"type": "integer", "description": "元素字节数（fp32=4, fp16=2），默认 4", "default": 4}, "tensor_count": {"type": "integer", "description": "同时驻留 UB 的张量缓冲份数，默认 3", "default": 3}, "ub_kb": {"type": "number", "description": "UB 可用容量 KB，默认 192", "default": 192}, "buffers": {"type": "integer", "description": "缓冲倍数（单缓冲 1、双缓冲 2），默认 2", "default": 2}}, "required": ["tile_elements"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            tile = args.get("tile_elements")
            if tile is None:
                raise ValueError("tile_elements is required")
            out = {"budget": ub_budget(tile, args.get("dtype_bytes", 4), args.get("tensor_count", 3), args.get("ub_kb", 192), args.get("buffers", 2), 32)}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

