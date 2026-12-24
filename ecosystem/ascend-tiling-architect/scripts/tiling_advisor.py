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

def core_split_plan(total_elements, tile_elements, num_cores):
    total, tile, cores = int(total_elements), int(tile_elements), int(num_cores)
    if total <= 0 or tile <= 0 or cores <= 0:
        raise ValueError("total_elements, tile_elements, num_cores must be positive")
    chunks = int(math.ceil(total / float(tile)))
    return {"total_chunks": chunks, "active_cores": min(chunks, cores), "idle_cores": max(0, cores - chunks), "last_chunk_elements": total - (chunks - 1) * tile, "tail_ratio": round((total - (chunks - 1) * tile) / float(tile), 4)}


import argparse
import json
import sys

def evaluate_tiles(candidates, total_elements, dtype_bytes, tensors, ub_kb, buffers, cores):
    rows = []
    for t in candidates:
        b = ub_budget(t, dtype_bytes, tensors, ub_kb, buffers, 32)
        cs = core_split_plan(total_elements, t, cores)
        aligned = (int(t) % max(1, 32 // int(dtype_bytes))) == 0
        score = (100 if b["fits"] else -1000) + (20 if aligned else -10) + min(30.0, (1.0 - cs["tail_ratio"]) * 15 + (cs["total_chunks"] / max(1, cs["active_cores"])) ) - cs["idle_cores"] * 0.5 - b["usage_ratio"] * 10
        rows.append({"tile_elements": int(t), "ub_fits": b["fits"], "ub_usage_ratio": b["usage_ratio"], "aligned_to_32B": aligned, "core_plan": cs, "score": round(score, 3)})
    rows.sort(key=lambda r: r["score"], reverse=True)
    feasible = [r for r in rows if r["ub_fits"] and r["aligned_to_32B"]]
    return {"total_elements": total_elements, "candidates": rows, "recommended_tile": feasible[0]["tile_elements"] if feasible else None, "feasible_count": len(feasible), "warnings": ["Static UB model only; verify real TPipe/TQue buffer count and CANN API constraints on target SOC."] if rows else []}

def main():
    p = argparse.ArgumentParser(description="Evaluate candidate tile sizes for Ascend C vector operators.")
    p.add_argument("--candidates", default="256,512,1024,2048,4096")
    p.add_argument("--total-elements", type=int, default=1048573)
    p.add_argument("--dtype-bytes", type=int, default=4)
    p.add_argument("--tensors", type=int, default=3)
    p.add_argument("--ub-kb", type=float, default=192)
    p.add_argument("--buffers", type=int, default=2)
    p.add_argument("--cores", type=int, default=20)
    a = p.parse_args()
    try:
        cands = [int(x.strip()) for x in a.candidates.split(",") if x.strip()]
        if not cands or a.cores < 1 or a.dtype_bytes < 1:
            raise ValueError("candidates must be non-empty positive integers and cores/dtype-bytes positive")
        out = evaluate_tiles(cands, a.total_elements, a.dtype_bytes, a.tensors, a.ub_kb, a.buffers, a.cores)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
