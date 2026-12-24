#!/usr/bin/env python3
"""数值误差分析与容差建议 Skill - self-contained CLI helper (pure Python standard library)."""
import argparse
import json
import sys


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


def run_main(argv=None):
    p = argparse.ArgumentParser(description='数值误差分析与容差建议 Skill')
    p.add_argument("--mode", choices=["check", "suggest"], default="check")
    p.add_argument("--reference", default="[1.0,2.0,3.0,-4.0]", help="JSON array of numbers")
    p.add_argument("--actual", default="[1.000001,2.0,3.00001,-4.0]", help="JSON array of numbers")
    p.add_argument("--atol", type=float, default=1e-5)
    p.add_argument("--rtol", type=float, default=1e-4)
    p.add_argument("--rel-errors", default="[1e-6,2e-6,5e-6,1e-5]", help="JSON array for suggest mode")
    p.add_argument("--dtype", default="fp32", choices=["fp32", "fp16", "bf16"])
    a = p.parse_args(argv)
    try:
        import json as _json
        ref_l = _json.loads(a.reference) if isinstance(a.reference, str) else a.reference
        act_l = _json.loads(a.actual) if isinstance(a.actual, str) else a.actual
        rel_l = _json.loads(a.rel_errors) if isinstance(a.rel_errors, str) else a.rel_errors
        result = (error_stats(ref_l, act_l, a.atol, a.rtol) if a.mode == "check" else suggest_tolerance(rel_l, a.dtype))
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(run_main())
