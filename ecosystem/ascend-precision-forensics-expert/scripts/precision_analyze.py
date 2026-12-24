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


import argparse
import json
import sys

def periodic_clusters(viol_idx, periods=(8, 16, 32)):
    out = {}
    for p in periods:
        buckets = {}
        for i in viol_idx:
            r = i % p
            buckets[r] = buckets.get(r, 0) + 1
        top = sorted(buckets.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        share = (top[0][1] / float(len(viol_idx))) if viol_idx and top else 0.0
        out[f"mod_{p}"] = {"top_residues": [{"residue": r, "count": c} for r, c in top], "top_share": round(share, 4)}
    return out

def analyze(ref, act, atol, rtol):
    st = error_stats(ref, act, atol, rtol)
    viol = []
    for i, (a, b) in enumerate(zip(ref, act)):
        d = abs(float(a) - float(b))
        if d > atol + rtol * abs(float(a)):
            viol.append(i)
    clusters = periodic_clusters(viol)
    best_mod, best_share = None, 0.0
    for k, v in clusters.items():
        if v["top_share"] > best_share:
            best_mod, best_share = k, v["top_share"]
    hint = "无精度违例或违例分散，优先检查算法近似、累加顺序或类型转换精度。"
    if st["violation_count"] >= 4 and best_share >= 0.6:
        hint = f"违例在下标周期 {best_mod} 上高度集中（最高占比 {best_share:.0%}），强烈建议排查向量宽度掩码、32B 对齐偏移或尾块步长计算。"
    return {"error_stats": st, "violation_index_sample": viol[:64], "periodicity_analysis": clusters, "diagnosis_hint": hint}

def main():
    p = argparse.ArgumentParser(description="Forensic analysis of numerical precision violations.")
    p.add_argument("--reference", default="[" + ",".join(["1.0"] * 32) + "]")
    p.add_argument("--actual", default="[" + ",".join(["1.0" if i % 8 != 3 else "1.5" for i in range(32)]) + "]")
    p.add_argument("--atol", type=float, default=1e-3)
    p.add_argument("--rtol", type=float, default=1e-3)
    a = p.parse_args()
    try:
        ref = json.loads(a.reference) if isinstance(a.reference, str) else a.reference
        act = json.loads(a.actual) if isinstance(a.actual, str) else a.actual
        out = analyze(ref, act, a.atol, a.rtol)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
