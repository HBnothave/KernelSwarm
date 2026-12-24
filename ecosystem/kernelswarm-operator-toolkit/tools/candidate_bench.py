"""精度门禁优先的分块候选基准工具（CPU NumPy 可复算版本）。"""
from __future__ import annotations

import math
import platform
import statistics
import time

import numpy as np
from openjiuwen.core.foundation.tool import Tool, ToolCard


def _ref(op, x, y):
    x = x.astype(np.float64)
    if op == "Add":
        return x + y.astype(np.float64)
    if op == "ReLU":
        return np.maximum(x, 0.0)
    return 0.5 * x * (1.0 + np.tanh(math.sqrt(2.0 / math.pi) * (x + 0.044715 * x ** 3)))


def _cand(op, x, y, chunk):
    out = np.empty_like(x)
    size = chunk or x.size
    for i in range(0, x.size, size):
        a, b = x[i:i + size], y[i:i + size]
        sl = out[i:i + size]
        if op == "Add":
            np.add(a, b, out=sl)
        elif op == "ReLU":
            np.maximum(a, np.float32(0), out=sl)
        else:
            sl[:] = 0.5 * a * (1.0 + np.tanh(np.float32(0.7978845608028654) * (a + 0.044715 * a * a * a)))
    return out


def _gate(op, spec_n, atol, rtol, chunk):
    rng = np.random.default_rng(20261126)
    sizes = list(dict.fromkeys([1, 7, 8, 15, 16, 31, 32, 33, 127, 255, 256, 257, 1023, 1024, 1025, spec_n]))
    for n in sizes:
        x = rng.uniform(-5, 5, n).astype(np.float32)
        y = rng.uniform(-5, 5, n).astype(np.float32)
        x[0] = 0.0
        exp = _ref(op, x, y)
        act = _cand(op, x, y, chunk)
        if not (np.all(np.isfinite(act)) and np.all(np.abs(act.astype(np.float64) - exp) <= atol + rtol * np.abs(exp))):
            return False
    return True


class CandidateBenchmarkTool(Tool):
    """先过精度门禁再计时，保留全部样本和中位数。"""

    def __init__(self) -> None:
        super().__init__(
            ToolCard(
                id="candidate_benchmark",
                name="candidate_benchmark",
                description=(
                    "精度门禁优先的分块候选基准：对指定算子与规模，逐个候选先做 16 组精度门禁，"
                    "只有通过的候选才做 warmup 3 次 + samples 9 次计时，保留全部样本并取中位数比较；"
                    "全部失败时拒绝给出性能结论。结果明确标注为 CPU NumPy 候选比较，绝不冒充 NPU 加速比。"
                ),
                input_params={
                    "type": "object",
                    "properties": {
                        "operator": {
                            "type": "string",
                            "enum": ["Add", "ReLU", "GELU"],
                            "description": "算子名，默认 Add",
                        },
                        "elements": {"type": "integer", "description": "元素总数（1–4194304），默认 1048576"},
                        "chunks": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "候选分块列表，默认 [256,1024,8192,0]（0 表示整段），最多 8 个",
                        },
                        "atol": {"type": "number", "description": "绝对容差，默认 1e-5"},
                        "rtol": {"type": "number", "description": "相对容差，默认 1e-5"},
                    },
                    "required": [],
                },
            )
        )

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        op = inputs.get("operator", "Add")
        n = int(inputs.get("elements", 1048576))
        chunks = inputs.get("chunks") or [256, 1024, 8192, 0]
        if op not in ("Add", "ReLU", "GELU"):
            return {"success": False, "error": "operator 仅支持 Add / ReLU / GELU"}
        if n < 1 or n > 4_194_304 or len(chunks) > 8 or any(int(c) < 0 for c in chunks):
            return {"success": False, "error": "elements 须在 1..4194304，chunks 非负且不超过 8 个"}
        atol, rtol = float(inputs.get("atol", 1e-5)), float(inputs.get("rtol", 1e-5))
        chunks = [int(c) for c in chunks]
        if len(set(chunks)) != len(chunks):
            return {"success": False, "error": "chunks 中不能有重复值"}

        rng = np.random.default_rng(20261126)
        x = rng.uniform(-5, 5, n).astype(np.float32)
        y = rng.uniform(-5, 5, n).astype(np.float32)
        rows = []
        for chunk in chunks:
            ok = _gate(op, n, atol, rtol, chunk)
            if not ok:
                rows.append({"chunk": chunk, "passed": False, "accepted": False, "samples_us": []})
                continue
            for _ in range(3):
                _cand(op, x, y, chunk)
            samples = []
            for _ in range(9):
                t0 = time.perf_counter_ns()
                _cand(op, x, y, chunk)
                samples.append((time.perf_counter_ns() - t0) / 1000.0)
            rows.append({
                "chunk": chunk,
                "label": f"分块 {chunk}" if chunk else "整段向量化",
                "passed": True,
                "samples_us": samples,
                "median_us": statistics.median(samples),
                "min_us": min(samples),
                "max_us": max(samples),
            })
        good = [r for r in rows if r["passed"]]
        if not good:
            return {"success": True, "passed": False, "error": "全部候选精度门禁失败，拒绝性能结论", "candidates": rows}
        best = min(good, key=lambda r: r["median_us"])
        for r in rows:
            r["accepted"] = r is best
        base = good[0]["median_us"]
        return {
            "success": True,
            "passed": True,
            "source": "cpu_measured",
            "device": platform.processor() or platform.machine(),
            "scope": "CPU NumPy 分块候选比较，不代表昇腾 NPU 加速比；上板结论须用真实 NPU 计时复测",
            "operator": op,
            "elements": n,
            "warmup": 3,
            "repeats": 9,
            "baseline_us": base,
            "best_us": best["median_us"],
            "speedup": base / best["median_us"],
            "best_chunk": best["chunk"],
            "candidates": rows,
        }
