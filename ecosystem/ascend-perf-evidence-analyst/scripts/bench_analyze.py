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


import argparse
import json
import math
import sys

def analyze_perf(samples, scope, precision_passed, baseline_median):
    st = bench_stats(samples, precision_passed, scope, warmup=3)
    vals = st["sorted_sample" if "sorted_sample" in st else "sorted"] if "sorted" in st or "sorted_sample" in st else sorted(float(x) for x in samples)
    med = st["median_ms"]
    outliers = [v for v in vals if med > 0 and (v > med * 1.5 or v < med * 0.5)]
    half = max(1, len(vals) // 2)
    first_mean = sum(vals[:half]) / half
    last_mean = sum(vals[-half:]) / half
    drift_ratio = round((last_mean - first_mean) / first_mean, 4) if first_mean else 0.0
    speedup = round(baseline_median / med, 4) if baseline_median and med else None
    return {"stats": st, "outlier_samples": outliers, "outlier_count": len(outliers), "first_half_vs_last_half_drift_ratio": drift_ratio, "suspected_thermal_or_throttling": abs(drift_ratio) > 0.08, "speedup_vs_baseline": speedup, "interpretation": "Publishable evidence" if st["publishable"] else "Do NOT publish as formal benchmark evidence until warnings are resolved."}

def main():
    p = argparse.ArgumentParser(description="Analyze operator benchmark timing samples and evidence quality.")
    p.add_argument("--samples", default="0.82,0.80,0.81,0.83,0.79,0.80,0.82,0.81,0.80,0.79,0.81,0.80")
    p.add_argument("--scope", default="npu")
    p.add_argument("--precision-passed", default="true")
    p.add_argument("--baseline-median", type=float, default=1.2)
    a = p.parse_args()
    try:
        vals = [float(x) for x in a.samples.split(",") if x.strip()]
        out = analyze_perf(vals, a.scope, a.precision_passed.lower() == "true", a.baseline_median)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
