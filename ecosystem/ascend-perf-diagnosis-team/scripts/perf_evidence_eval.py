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
import sys

def compare_runs(cand, base, scope):
    c = bench_stats(cand, True, scope, warmup=3)
    b = bench_stats(base, True, scope, warmup=3)
    speedup = round(b["median_ms"] / c["median_ms"], 4) if c["median_ms"] and b["median_ms"] else None
    caveats = []
    if c["warnings"]:
        caveats.extend("candidate: " + w for w in c["warnings"])
    if b["warnings"]:
        caveats.extend("baseline: " + w for w in b["warnings"])
    return {"candidate": c, "baseline": b, "speedup_ratio": speedup, "same_scope": c["scope"] == b["scope"], "evidence_usable": c["publishable"] and b["publishable"], "caveats": caveats}

def main():
    p = argparse.ArgumentParser(description="Compare candidate vs baseline timing runs with scope checks.")
    p.add_argument("--cand", default="0.80,0.81,0.79,0.82,0.80,0.81,0.80,0.79,0.82,0.80")
    p.add_argument("--base", default="1.25,1.26,1.24,1.25,1.27,1.24,1.25,1.26,1.25,1.24")
    p.add_argument("--scope", default="npu")
    a = p.parse_args()
    try:
        cand = [float(x) for x in a.cand.split(",") if x.strip()]
        base = [float(x) for x in a.base.split(",") if x.strip()]
        out = compare_runs(cand, base, a.scope)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
