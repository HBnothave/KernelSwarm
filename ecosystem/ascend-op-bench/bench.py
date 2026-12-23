#!/usr/bin/env python3
"""ascend-op-bench: chunk-config micro-benchmark with an accuracy gate first."""
import argparse
import json
import math
import platform
import statistics
import sys
import time

import numpy as np


def reference(op, x, y):
    x = x.astype(np.float64)
    if op == "Add":
        return x + y.astype(np.float64)
    if op == "ReLU":
        return np.maximum(x, 0.)
    return .5 * x * (1. + np.tanh(math.sqrt(2 / math.pi) * (x + .044715 * x ** 3)))


def candidate(op, x, y, chunk=0):
    out = np.empty_like(x)
    size = chunk or x.size
    for i in range(0, x.size, size):
        a, b = x[i:i + size], y[i:i + size]
        if op == "Add":
            np.add(a, b, out=out[i:i + size])
        elif op == "ReLU":
            np.maximum(a, np.float32(0), out=out[i:i + size])
        else:
            out[i:i + size] = .5 * a * (1. + np.tanh(np.float32(.7978845608028654) * (a + .044715 * a * a * a)))
    return out


def validate(spec, *, inject_fault=False, chunk=0):
    rng = np.random.default_rng(spec["seed"])
    sizes = list(dict.fromkeys([1, 7, 8, 15, 16, 31, 32, 33, 127, 255, 256, 257, 1023, 1024, 1025, spec["elements"]]))
    cases, passed = [], True
    for n in sizes:
        x = rng.uniform(-5, 5, n).astype(np.float32)
        y = rng.uniform(-5, 5, n).astype(np.float32)
        x[0] = 0
        if n > 1:
            x[1] = -0.
        expected = reference(spec["operator"], x, y)
        actual = candidate(spec["operator"], x, y, chunk)
        if inject_fault:
            actual[-1] += np.float32(.25)
        delta = np.abs(actual.astype(np.float64) - expected)
        limit = spec["atol"] + spec["rtol"] * np.abs(expected)
        ok = bool(np.all(np.isfinite(actual)) and np.all(delta <= limit))
        passed &= ok
        cases.append({"elements": n, "passed": ok, "max_abs_error": float(delta.max()),
                      "violations": int(np.count_nonzero(delta > limit))})
    return {"passed": passed, "cases": cases, "case_count": len(cases),
            "max_abs_error": max(c["max_abs_error"] for c in cases),
            "formula": "abs(actual-reference) <= atol + rtol * abs(reference)",
            "injected_fault": inject_fault}


def search_configs(budget, preferred=None):
    remaining = [1024, 8192, 0]
    if preferred in remaining:
        remaining.remove(preferred)
        remaining.insert(0, preferred)
    return [256, *remaining][:budget]


def benchmark(spec, budget=4, preferred=None):
    rng = np.random.default_rng(spec["seed"])
    x, y = [rng.uniform(-5, 5, spec["elements"]).astype(np.float32) for _ in range(2)]
    rows = []
    for chunk in search_configs(budget, preferred):
        check = validate(spec, chunk=chunk)
        if not check["passed"]:
            rows.append({"chunk": chunk, "passed": False, "accepted": False, "samples_us": []})
            continue
        for _ in range(3):
            candidate(spec["operator"], x, y, chunk)
        samples = []
        for _ in range(9):
            t = time.perf_counter_ns()
            candidate(spec["operator"], x, y, chunk)
            samples.append((time.perf_counter_ns() - t) / 1000)
        rows.append({"chunk": chunk, "label": f"分块 {chunk}" if chunk else "整段向量化", "passed": True,
                     "samples_us": samples, "median_us": statistics.median(samples),
                     "min_us": min(samples), "max_us": max(samples)})
    good = [r for r in rows if r["passed"]]
    if not good:
        raise ValueError("全部候选精度失败，拒绝性能结论")
    best = min(good, key=lambda r: r["median_us"])
    for r in rows:
        r["accepted"] = r is best
    base = good[0]["median_us"]
    return {"source": "cpu_measured", "device": platform.processor() or platform.machine(),
            "scope": "CPU NumPy 分块候选比较，不代表昇腾 NPU 加速比", "warmup": 3, "repeats": 9,
            "baseline_us": base, "best_us": best["median_us"], "speedup": base / best["median_us"],
            "best_chunk": best["chunk"], "candidates": rows}


def main(argv=None):
    p = argparse.ArgumentParser(description="Benchmark NumPy chunk candidates after an accuracy gate.")
    p.add_argument("--spec", required=True, help="规格 JSON")
    p.add_argument("--budget", type=int, default=4, choices=[1, 2, 3, 4])
    p.add_argument("--preferred", type=int, default=None)
    args = p.parse_args(argv)
    raw = json.loads(open(args.spec, encoding="utf-8").read())
    op = str(raw.get("operator", "")).strip().lower()
    opmap = {"add": "Add", "relu": "ReLU", "gelu": "GELU"}
    if op not in opmap:
        print(json.dumps({"ok": False, "error": "operator 必须是 Add / ReLU / GELU"}, ensure_ascii=False))
        return 2
    spec = dict(raw)
    spec["operator"] = opmap[op]
    spec.setdefault("elements", math.prod(spec["shape"]))
    spec.setdefault("atol", 1e-5)
    spec.setdefault("rtol", 1e-5)
    spec.setdefault("seed", 20261126)
    try:
        result = benchmark(spec, budget=args.budget, preferred=args.preferred)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
