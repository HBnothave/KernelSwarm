"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


import math

def _num_list(xs, name="values"):
    if not isinstance(xs, list) or not xs:
        raise ValueError(f"{name} must be a non-empty list")
    if len(xs) > 100000:
        raise ValueError(f"{name} length exceeds 100000 limit")
    out = []
    for v in xs:
        f = float(v)
        if not math.isfinite(f):
            raise ValueError(f"{name} contains non-finite value")
        out.append(f)
    return out

def error_stats(reference, actual, atol=1e-5, rtol=1e-4):
    ref = _num_list(reference, "reference")
    act = _num_list(actual, "actual")
    if len(ref) != len(act):
        raise ValueError("reference and actual must have identical length")
    a = float(atol)
    r = float(rtol)
    if a < 0 or r < 0 or a > 1.0 or r > 1.0:
        raise ValueError("atol and rtol must be within [0, 1]")
    n = len(ref)
    abs_errs = [abs(act[i] - ref[i]) for i in range(n)]
    rel_errs = [abs_errs[i] / max(abs(ref[i]), 1e-12) for i in range(n)]
    viol = []
    for i in range(n):
        bound = a + r * abs(ref[i])
        if abs_errs[i] > bound:
            viol.append(i)
    sorted_abs = sorted(abs_errs)
    max_idx = max(range(n), key=lambda i: abs_errs[i])
    return {
        "count": n,
        "pass": len(viol) == 0,
        "atol": a, "rtol": r,
        "max_abs_error": round(max(abs_errs), 12),
        "mean_abs_error": round(sum(abs_errs) / n, 12),
        "rmse": round(math.sqrt(sum(e * e for e in abs_errs) / n), 12),
        "p95_abs_error": round(sorted_abs[min(n - 1, int(math.ceil(0.95 * n)) - 1)], 12),
        "max_rel_error": round(max(rel_errs), 12),
        "violation_count": len(viol),
        "violation_ratio": round(len(viol) / n, 8),
        "first_violation_indices": viol[:20],
        "max_error_index": max_idx
    }

def suggest_tolerance(rel_errors, dtype="fp32"):
    errs = sorted(_num_list(rel_errors, "rel_errors"))
    if any(e < 0 for e in errs):
        raise ValueError("rel_errors must be non-negative relative error magnitudes")
    d = dtype.lower()
    if d not in ("fp32", "fp16", "bf16"):
        raise ValueError("dtype must be fp32, fp16 or bf16")
    n = len(errs)
    p50 = errs[min(n - 1, int(math.ceil(0.5 * n)) - 1)]
    p95 = errs[min(n - 1, int(math.ceil(0.95 * n)) - 1)]
    p99 = errs[min(n - 1, int(math.ceil(0.99 * n)) - 1)]
    factor = {"fp32": 2.0, "fp16": 3.0, "bf16": 4.0}[d]
    floor = {"fp32": 1e-6, "fp16": 1e-4, "bf16": 5e-3}[d]
    return {
        "dtype": d,
        "percentiles_rel_error": {"p50": round(p50, 10), "p95": round(p95, 10), "p99": round(p99, 10)},
        "suggested_rtol_initial": round(max(floor, p99 * factor), 10),
        "suggested_atol_initial": round(max(floor * 10, max(errs) * 0.001 * factor), 10),
        "method_note": "Initial tolerance = observed p99 * safety factor with dtype floor; atol heuristic assumes normalized magnitude. Must be validated on full test matrix before release."
    }



class ArrayErrorStatsTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="array_error_stats_tool", name="array_error_stats_tool", description='输入等长 reference 与 actual 数值数组及 atol/rtol，返回 pass 布尔值、max_abs/RMSE/P95/max_rel 误差、违例数量与前 20 个违例下标，支持审核外部 NPU 输出数值。', input_params={"type": "object", "properties": {"reference": {"type": "array", "items": {"type": "number"}, "description": "FP64 参考数值数组"}, "actual": {"type": "array", "items": {"type": "number"}, "description": "候选/NPU 实际数值数组"}, "atol": {"type": "number", "description": "绝对容差，默认 1e-5", "default": 1e-05}, "rtol": {"type": "number", "description": "相对容差，默认 1e-4", "default": 0.0001}}, "required": ["reference", "actual"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            out = error_stats(args.get("reference"), args.get("actual"), args.get("atol", 1e-5), args.get("rtol", 1e-4))
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

