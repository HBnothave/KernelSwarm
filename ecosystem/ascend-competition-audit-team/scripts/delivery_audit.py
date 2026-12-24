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

import hashlib
import re

REQUIRED_DEFAULT = ["operator", "atol", "rtol", "passed"]

def sha256_text(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def check_report_fields(report, required=None):
    if not isinstance(report, dict):
        raise ValueError("report must be a JSON object")
    keys = list(required) if required else list(REQUIRED_DEFAULT)
    missing = []
    for k in keys:
        cur = report
        found = True
        for part in str(k).split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                found = False
                break
        if not found:
            missing.append(k)
    finite_ok = True
    for k in ("max_abs_error", "mean_abs_error"):
        if k in report and isinstance(report[k], (int, float)):
            import math
            if not math.isfinite(report[k]):
                finite_ok = False
    passed_val = report.get("passed", report.get("pass"))
    return {"valid": not missing and finite_ok, "missing_fields": missing, "numeric_finite_ok": finite_ok,
            "gate_pass_flag": passed_val if isinstance(passed_val, bool) else None,
            "checked_keys": keys}

def validate_sha256_list(items):
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list of {path, sha256}")
    seen = set()
    dup = []
    bad = []
    for i, it in enumerate(items):
        if not isinstance(it, dict) or not isinstance(it.get("path"), str) or not it.get("path"):
            bad.append({"index": i, "reason": "missing path"})
            continue
        p = it["path"]
        h = str(it.get("sha256", "")).lower()
        if not re.fullmatch(r"[0-9a-f]{64}", h):
            bad.append({"path": p, "reason": "sha256 must be 64 lowercase hex chars"})
        if p in seen:
            dup.append(p)
        seen.add(p)
    return {"count": len(items), "unique_paths": len(seen), "valid": not bad and not dup,
            "duplicates": dup, "bad_entries": bad}


import argparse
import json
import sys

REQUIRED_ITEMS = {
    "kernel_source": ["kernel.asc", "kernel.cpp", "op_kernel"],
    "host_tiling_source": ["tiling", "op_host"],
    "build_config": ["CMakeLists.txt", "build.sh", "cmake"],
    "readme_steps": ["README.md", "README"],
    "precision_report": ["precision", "accuracy", "test_report"],
    "benchmark_evidence": ["benchmark", "perf_report", "timing"],
}

def audit_delivery(files, bench_json):
    names = [str(f) for f in files]
    missing = []
    matched = {}
    for key, kws in REQUIRED_ITEMS.items():
        hit = [n for n in names if any(k.lower() in n.lower() for k in kws)]
        matched[key] = hit
        if not hit:
            missing.append(key)
    bench_ok = None
    if bench_json:
        b = json.loads(bench_json)
        st = bench_stats(b.get("samples_ms"), bool(b.get("precision_passed")), str(b.get("scope", "unknown")), 3)
        reported = b.get("median_ms")
        bench_ok = {"recomputed_publishable": st["publishable"], "median_matches": (abs(float(reported) - st["median_ms"]) <= max(1e-6, 0.01 * st["median_ms"])) if reported is not None else False, "recomputed_median": st["median_ms"]}
    return {"file_count": len(names), "category_matches": matched, "missing_categories": missing, "benchmark_cross_check": bench_ok, "submission_ready_static": not missing and (bench_ok is None or (bench_ok["recomputed_publishable"] and bench_ok["median_matches"]))}

def main():
    p = argparse.ArgumentParser(description="Cross-check competition delivery file list and benchmark report.")
    p.add_argument("--files", default="op_kernel/add_kernel.asc,op_host/add_tiling.cpp,CMakeLists.txt,README.md,docs/precision_report.md,docs/benchmark_report.md")
    p.add_argument("--bench-json", default='{"samples_ms":[0.8,0.81,0.79,0.82,0.8,0.81,0.79,0.8,0.81],"median_ms":0.8,"precision_passed":true,"scope":"npu"}')
    a = p.parse_args()
    try:
        files = [x.strip() for x in a.files.split(",") if x.strip()]
        out = audit_delivery(files, a.bench_json)
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
