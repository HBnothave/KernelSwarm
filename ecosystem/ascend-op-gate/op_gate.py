"""FP64-reference precision gate for small elementwise NumPy candidates."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
from pathlib import Path

import numpy as np

SUPPORTED = {"add", "relu", "gelu"}
BASE_SIZES = [1, 7, 8, 15, 16, 31, 32, 33, 127, 255, 256, 257, 1023, 1024, 1025]


def load_spec(path: Path) -> dict:
    spec = json.loads(path.read_text(encoding="utf-8"))
    required = {"operator", "shape", "dtype", "atol", "rtol"}
    missing = required - spec.keys()
    if missing:
        raise ValueError(f"spec 缺少字段: {sorted(missing)}")
    op = str(spec["operator"]).lower()
    if op not in SUPPORTED:
        raise ValueError(f"不支持的算子: {op}")
    shape = spec["shape"]
    if not isinstance(shape, list) or not 1 <= len(shape) <= 6:
        raise ValueError("shape 必须是 1–6 维数组")
    if any(not isinstance(d, int) or d <= 0 for d in shape):
        raise ValueError("shape 必须为正整数")
    if int(np.prod(shape)) > 4_194_304:
        raise ValueError("元素数超过 4,194,304")
    if str(spec["dtype"]).lower() != "float32":
        raise ValueError("仅支持 float32")
    for key in ("atol", "rtol"):
        value = float(spec[key])
        if not np.isfinite(value) or not 0 <= value <= 0.1:
            raise ValueError(f"{key} 必须在 0–0.1 之间")
    spec["operator"] = op
    spec["seed"] = int(spec.get("seed", 20261126))
    return spec


def reference(op: str, inputs: dict) -> np.ndarray:
    x = inputs["x"].astype(np.float64)
    if op == "add":
        return x + inputs["y"].astype(np.float64)
    if op == "relu":
        return np.maximum(x, 0.0)
    return 0.5 * x * (1.0 + np.tanh(np.sqrt(2.0 / np.pi) * (x + 0.044715 * x**3)))


def load_candidate(path: Path):
    spec = importlib.util.spec_from_file_location("op_candidate", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"无法加载候选: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "run", None)):
        raise ValueError("候选必须定义 run(inputs)")
    return module.run


def make_inputs(op: str, size: int, seed: int) -> dict:
    rng = np.random.default_rng(seed + size)
    x = rng.standard_normal(size, dtype=np.float32)
    x[0] = 0.0
    x[-1] = -0.0
    if size > 2:
        x[1] = -3.5
    inputs = {"x": x}
    if op == "add":
        y = rng.standard_normal(size, dtype=np.float32)
        y[0] = 0.0
        inputs["y"] = y
    return inputs


def compare(op: str, run, size: int, atol: float, rtol: float, seed: int) -> dict:
    inputs = make_inputs(op, size, seed)
    expected = reference(op, inputs)
    actual = np.asarray(run({k: v.copy() for k, v in inputs.items()}))
    if actual.shape != expected.shape:
        return {"size": size, "pass": False, "error": f"shape {actual.shape} != {expected.shape}"}
    actual64 = actual.astype(np.float64)
    finite = bool(np.all(np.isfinite(actual64)))
    diff = np.abs(actual64 - expected)
    tolerance = atol + rtol * np.abs(expected)
    failures = np.argwhere(diff > tolerance)
    max_abs = float(diff.max()) if diff.size else 0.0
    denom = np.maximum(np.abs(expected), np.finfo(np.float64).tiny)
    max_rel = float((diff / denom).max()) if diff.size else 0.0
    return {
        "size": size,
        "pass": bool(finite and failures.size == 0),
        "finite": finite,
        "failures": int(failures.size),
        "first_failure_index": failures[0].tolist() if failures.size else None,
        "max_abs_error": max_abs,
        "max_rel_error": max_rel,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="FP64 reference precision gate")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        run = load_candidate(args.candidate)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"输入错误: {exc}", file=sys.stderr)
        return 2

    sizes = []
    for size in [int(np.prod(spec["shape"]))] + BASE_SIZES:
        if size not in sizes:
            sizes.append(size)
    cases = [compare(spec["operator"], run, size, float(spec["atol"]), float(spec["rtol"]), spec["seed"]) for size in sizes]
    passed = all(case["pass"] for case in cases)
    report = {
        "pass": passed,
        "operator": spec["operator"],
        "shape": spec["shape"],
        "dtype": spec["dtype"],
        "atol": spec["atol"],
        "rtol": spec["rtol"],
        "seed": spec["seed"],
        "cases": cases,
        "failed_cases": [case for case in cases if not case["pass"]],
        "max_abs_error": max((case.get("max_abs_error", 0.0) for case in cases), default=0.0),
        "max_rel_error": max((case.get("max_rel_error", 0.0) for case in cases), default=0.0),
        "candidate_sha256": hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
