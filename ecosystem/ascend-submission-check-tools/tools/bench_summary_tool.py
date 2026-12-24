"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


import math

def bench_stats(samples, precision_passed=True, scope="npu", warmup=3):
    if not isinstance(samples, list) or len(samples) < 3:
        raise ValueError("samples must contain at least 3 timing values (ms)")
    if len(samples) > 10000:
        raise ValueError("samples exceeds 10000 limit")
    vals = []
    for v in samples:
        f = float(v)
        if not math.isfinite(f) or f <= 0:
            raise ValueError("timing samples must be positive finite numbers (ms)")
        vals.append(f)
    ordered = sorted(vals)
    n = len(vals)
    med = (ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0)
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / max(1, n - 1)
    cv = math.sqrt(var) / mean if mean > 0 else 0.0
    p90 = ordered[min(n - 1, int(math.ceil(0.9 * n)) - 1)]
    warnings = []
    if not precision_passed:
        warnings.append("Precision gate NOT passed; performance numbers must not be published as valid comparisons.")
    if n < 9:
        warnings.append("Sample count < 9; KernelSwarm convention uses warmup=3 and >=9 retained samples.")
    if cv > 0.05:
        warnings.append("Coefficient of variation > 5%; timing noise is high, re-measure under stable load.")
    return {
        "count": n, "median_ms": round(med, 6), "mean_ms": round(mean, 6),
        "min_ms": round(min(vals), 6), "max_ms": round(max(vals), 6),
        "p90_ms": round(p90, 6), "cv": round(cv, 6),
        "precision_passed": bool(precision_passed), "warmup": int(warmup),
        "scope": scope,
        "publishable": bool(precision_passed) and n >= 9 and cv <= 0.05,
        "warnings": warnings,
        "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
    }



class BenchSummaryTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="bench_summary_tool", name="bench_summary_tool", description='输入多个候选的名称、计时样本数组（ms）、精度通过标志与 scope，对每个候选跑统计门禁，仅对通过精度且样本合规的候选按 median_ms 排序给出推荐。', input_params={"type": "object", "properties": {"candidates": {"type": "array", "description": "列表元素：{\"name\":\"candA\", \"samples\":[0.8,...], \"precision_passed\":true, \"scope\":\"npu\"}"}}, "required": ["candidates"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            cl = args.get("candidates")
            if not isinstance(cl, list) or not cl or len(cl) > 20:
                raise ValueError("candidates must be a list of 1..20 items")
            rows = []
            for c in cl:
                if not isinstance(c, dict) or not c.get("name"):
                    raise ValueError("each candidate needs a name")
                st = bench_stats(c.get("samples"), bool(c.get("precision_passed", False)), str(c.get("scope", "cpu")), int(c.get("warmup", 3)))
                rows.append({"name": c["name"], "median_ms": st["median_ms"], "cv": st["cv"], "precision_passed": st["precision_passed"], "publishable": st["publishable"], "scope": st["scope"], "warnings": st["warnings"]})
            eligible = sorted([r for r in rows if r["precision_passed"] and r["publishable"]], key=lambda r: r["median_ms"])
            scopes = sorted(set(r["scope"] for r in rows))
            if len(scopes) > 1:
                rows_warn = "Mixed measurement scopes detected (cpu/npu); never rank across different scopes directly."
            else:
                rows_warn = "All candidates share scope=" + scopes[0]
            out = {"ranking_eligible_only": eligible, "all_candidates": rows, "recommendation": eligible[0]["name"] if eligible else None, "scope_check": rows_warn}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

