#!/usr/bin/env python3
"""算子基准计时证据核验 Skill - self-contained CLI helper (pure Python standard library)."""
import argparse
import json
import sys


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


def run_main(argv=None):
    p = argparse.ArgumentParser(description='算子基准计时证据核验 Skill')
    p.add_argument("--samples", default="0.82,0.80,0.81,0.83,0.79,0.80,0.82,0.81,0.80")
    p.add_argument("--precision-passed", default="true", choices=["true", "false"])
    p.add_argument("--scope", default="npu", choices=["npu", "cpu"])
    p.add_argument("--warmup", type=int, default=3)
    a = p.parse_args(argv)
    try:
        samples = [float(x) for x in str(a.samples).split(",") if x.strip()]
        result = bench_stats(samples, a.precision_passed == "true", a.scope, a.warmup)
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(run_main())
