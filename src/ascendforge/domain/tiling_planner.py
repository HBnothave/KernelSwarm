"""初始 Tiling 规划（T5.6，spec 5.2.1-3）。

基于张量规格与目标 SoC 求解 Tiling 参数，满足 UB 容量约束，返回参数+选型理由+`ub_feasible`。
"""

from __future__ import annotations

from ascendforge.models.operator import OperatorSpec, TargetSpec, TilingPlan

_BYTES: dict[str, int] = {"float16": 2, "float32": 4, "bfloat16": 2, "int8": 1, "int32": 4, "uint8": 1}


class TilingPlanner:
    def plan_tiling(self, spec: OperatorSpec, target: TargetSpec) -> TilingPlan:
        n = max((t.element_count for t in (*spec.inputs, *spec.outputs)), default=1024)
        dtype = (spec.inputs[0].dtype if spec.inputs else spec.outputs[0].dtype)
        elem_bytes = _BYTES[dtype.value]
        buffer_num = 2  # 双缓冲

        max_elems_per_tile = max(1, (target.ub_size_bytes // buffer_num) // elem_bytes)
        elems_per_core = -(-n // target.core_num)               # ceil
        if elems_per_core <= max_elems_per_tile:
            block_dim = target.core_num
            tile_num = 1
        else:
            block_dim = min(target.core_num, max(1, n // max_elems_per_tile))
            per_core = -(-n // block_dim)
            tile_num = -(-per_core // max_elems_per_tile)

        tile_elems = min(max_elems_per_tile, -(-n // max(1, block_dim * tile_num)))
        ub_usage = tile_elems * elem_bytes * buffer_num
        ub_feasible = ub_usage <= target.ub_size_bytes

        rationale = (
            f"按 {target.core_num} 核与双缓冲计算，单 tile {tile_elems} 元素"
            f"（{elem_bytes}B/元素），UB 占用 {ub_usage}B / 上限 {target.ub_size_bytes}B"
        )
        return TilingPlan(
            block_dim=block_dim, tile_num=tile_num, ub_usage_bytes=ub_usage,
            ub_feasible=ub_feasible, buffer_num=buffer_num, rationale=rationale,
        )