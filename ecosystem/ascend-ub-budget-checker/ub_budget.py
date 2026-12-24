#!/usr/bin/env python3
"""昇腾 UB 内存预算检查 Skill - self-contained CLI helper (pure Python standard library)."""
import argparse
import json
import sys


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


def run_main(argv=None):
    p = argparse.ArgumentParser(description='昇腾 UB 内存预算检查 Skill')
    p.add_argument("--tile", type=int, default=2048)
    p.add_argument("--dtype-bytes", type=int, default=4)
    p.add_argument("--tensors", type=int, default=3)
    p.add_argument("--ub-kb", type=float, default=192)
    p.add_argument("--buffers", type=int, default=2)
    p.add_argument("--align", type=int, default=32)
    a = p.parse_args(argv)
    try:
        pass
        result = ub_budget(a.tile, a.dtype_bytes, a.tensors, a.ub_kb, a.buffers, a.align)
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(run_main())
