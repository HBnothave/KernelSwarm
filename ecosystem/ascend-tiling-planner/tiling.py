#!/usr/bin/env python3
"""昇腾向量算子 Tiling 分块、32B 对齐与 UB 内存预算规划器（纯标准库）。"""
from __future__ import annotations

import argparse
import json
import math


def plan_tiling(
    elements: int,
    dtype_bytes: int = 4,
    tensors: int = 3,
    ub_kb: float = 192.0,
    cores: int = 40,
    min_tile: int = 64,
    max_tile: int = 4096,
    max_candidates: int = 6,
) -> dict:
    """计算满足 UB 容量与 32B（fp32 下 8 元素）对齐约束的候选 tile。"""
    if elements < 1 or elements > 1_073_741_824:
        raise ValueError("elements 须在 1 到 1,073,741,824 之间")
    if dtype_bytes not in (1, 2, 4, 8):
        raise ValueError("dtype_bytes 仅支持 1 / 2 / 4 / 8")
    if tensors < 1 or tensors > 8:
        raise ValueError("tensors（参与同时在 UB 中的输入+输出张量数）须在 1–8 之间")
    if ub_kb <= 0 or cores < 1 or cores > 1024:
        raise ValueError("ub_kb 必须为正，cores 须在 1–1024 之间")
    if min_tile < 8 or max_tile < min_tile or min_tile % 8 or max_tile % 8:
        raise ValueError("min_tile / max_tile 须为 8 的正整数倍（32B 对齐要求 8 个 fp32）")

    ub_bytes = int(ub_kb * 1024)
    # 对齐粒度：最小 32B 对应的元素数
    align_elems = max(1, 32 // dtype_bytes)
    per_buf_bytes = dtype_bytes * elements

    # 对每个 buffers 深度（单缓冲 1 / 双缓冲 2）估算单个 tile 的 UB 占用
    results = []
    rejected = []
    for buffers in (2, 1):
        ub_per_elem = dtype_bytes * tensors * buffers
        max_fit_tile = (ub_bytes // ub_per_elem) // align_elems * align_elems
        if max_fit_tile < align_elems:
            rejected.append({
                "buffers": buffers,
                "reason": f"UB 预算 {ub_kb}KB 不足以容纳 {tensors} 个张量 × {buffers} 缓冲的最小对齐块",
            })
            continue
        # 生成几何序列候选并强制对齐到 align_elems
        cap_max = min(max_tile, max_fit_tile)
        cap_min = max(min_tile, align_elems)
        if cap_min > cap_max:
            rejected.append({"buffers": buffers, "reason": f"min_tile={min_tile} 超过该深度 UB 可容纳上限 {max_fit_tile}"})
            continue
        # 工程惯例采用 2 的幂次分块（与 256/1024/4096 等常用 tile 档位一致）
        raw = [2 ** k for k in range(3, 24) if cap_min <= (2 ** k) <= cap_max]
        tiles = []
        for t in raw:
            t_aligned = (t // align_elems) * align_elems
            if cap_min <= t_aligned <= cap_max and t_aligned not in tiles:
                tiles.append(t_aligned)

        for tile in tiles:
            ub_usage = tile * ub_per_elem
            waves = math.ceil(elements / (tile * cores))
            total_chunks = math.ceil(elements / tile)
            tail = elements % tile
            padded_tail = ((tail + align_elems - 1) // align_elems * align_elems) if tail else 0
            # 综合评分：波次越少并行效率越高；同等波次下越接近满载越好；双缓冲优先
            wave_eff = elements / (tile * cores * waves)
            score = round(wave_eff - 0.025 * math.log2(max(1.0, waves)) + (0.015 if buffers == 2 else 0.0) - tail_penalty(tail, elements), 6)
            results.append({
                "tile": tile,
                "buffers": buffers,
                "ub_usage_bytes": ub_usage,
                "ub_usage_kb": round(ub_usage / 1024, 2),
                "ub_utilization": round(ub_usage / ub_bytes, 4),
                "total_chunks": total_chunks,
                "tail_elements": tail,
                "padded_tail_elements": padded_tail,
                "waves_over_cores": waves,
                "score": score,
                "tile_aligned_32b": (tile * dtype_bytes) % 32 == 0,
            })

    # 去重（同 tile 同 buffers 已在序列生成时去重），按分数排序后取前 max_candidates
    results.sort(key=lambda r: (-r["score"], r["ub_usage_kb"], r["tile"]))
    best = results[:max_candidates] if results else []
    return {
        "input": {
            "elements": elements,
            "dtype_bytes": dtype_bytes,
            "tensors_in_ub": tensors,
            "ub_kb": ub_kb,
            "cores": cores,
            "align_bytes": 32,
            "align_elements": align_elems,
        },
        "best": best[0] if best else None,
        "candidates": best,
        "rejected": rejected,
        "notes": [
            "本规划只做静态容量与对齐计算，不预测真实 NPU 时延；最终 tile 须以精度门禁通过后的实测中位数为准。",
            "UB 可用容量随具体 SoC（如 910B / 910Pro）与算子额外临时缓冲占用而变化，可用 --ub-kb 指定实测可用预算。",
            "尾块非 32B 对齐时，kernel 内应使用 DataCopyPad 搬运并避免越界写回，本工具已给出 padded_tail_elements。",
        ],
    }


def tail_penalty(tail: int, elements: int) -> float:
    if tail == 0 or elements < 1024:
        return 0.0
    # 极小尾块相对大 tile 会造成额外一轮搬运；仅作轻量权重，不作性能承诺
    return min(0.05, (32.0 / max(tail, 1)) * 0.002)


def main(argv=None):
    p = argparse.ArgumentParser(description="昇腾向量算子 Tiling 与 UB 预算规划")
    p.add_argument("--elements", type=int, required=True, help="张量元素总数")
    p.add_argument("--dtype-bytes", type=int, default=4, help="单元素字节数：fp32=4（默认），fp16/bf16=2")
    p.add_argument("--tensors", type=int, default=3, help="同时驻留 UB 的张量数，如双输入单输出=3（默认）")
    p.add_argument("--ub-kb", type=float, default=192.0, help="可用 UB 预算 KB，默认 192")
    p.add_argument("--cores", type=int, default=40, help="参与调度的向量核数，默认 40")
    p.add_argument("--min-tile", type=int, default=64, help="最小 tile（8 的倍数），默认 64")
    p.add_argument("--max-tile", type=int, default=4096, help="最大 tile（8 的倍数），默认 4096")
    p.add_argument("--max-candidates", type=int, default=6, help="输出候选数，默认 6")
    a = p.parse_args(argv)
    try:
        res = plan_tiling(
            a.elements, a.dtype_bytes, a.tensors, a.ub_kb,
            a.cores, a.min_tile, a.max_tile, a.max_candidates,
        )
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
