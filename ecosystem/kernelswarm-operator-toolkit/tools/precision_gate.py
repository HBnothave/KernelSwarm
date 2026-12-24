"""精度门禁工具：FP64 参考对比与外部数值数组混合容差审核。"""
from __future__ import annotations

import math

import numpy as np
from openjiuwen.core.foundation.tool import Tool, ToolCard


def reference(op: str, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    x = x.astype(np.float64)
    if op == "Add":
        return x + y.astype(np.float64)
    if op == "ReLU":
        return np.maximum(x, 0.0)
    return 0.5 * x * (1.0 + np.tanh(math.sqrt(2.0 / math.pi) * (x + 0.044715 * x ** 3)))


def candidate(op: str, x: np.ndarray, y: np.ndarray, chunk: int = 0) -> np.ndarray:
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


class PrecisionGateTool(Tool):
    """混合容差精度门禁：支持模拟候选自检或直接审核外部数值结果。"""

    def __init__(self) -> None:
        super().__init__(
            ToolCard(
                id="precision_gate",
                name="precision_gate",
                description=(
                    "精度优先门禁：判定 abs(actual-reference) <= atol + rtol*abs(reference)，同时检查非有限值。"
                    "模式 simulate：对 Add/ReLU/GELU 跑 16 组边界与随机规模 FP32 候选 vs FP64 独立参考；"
                    "模式 arrays：直接审核用户传入的 reference 与 actual 数值数组（例如 NPU 实测输出）。"
                    "返回 pass/fail、最大绝对误差、违例数与前 10 个违例下标。精度未过不得进入性能结论。"
                ),
                input_params={
                    "type": "object",
                    "properties": {
                        "mode": {
                            "type": "string",
                            "enum": ["simulate", "arrays"],
                            "description": "simulate 跑内置算子自检；arrays 审核外部数组",
                        },
                        "operator": {
                            "type": "string",
                            "enum": ["Add", "ReLU", "GELU"],
                            "description": "simulate 模式算子，默认 Add",
                        },
                        "elements": {"type": "integer", "description": "simulate 主用例元素数，默认 8192"},
                        "chunk": {"type": "integer", "description": "simulate 候选分块大小，0 表示整段"},
                        "atol": {"type": "number", "description": "绝对容差，默认 1e-5"},
                        "rtol": {"type": "number", "description": "相对容差，默认 1e-5"},
                        "reference": {
                            "type": "array",
                            "items": {"type": "number"},
                            "description": "arrays 模式参考结果数组（FP64 参考或 golden）",
                        },
                        "actual": {
                            "type": "array",
                            "items": {"type": "number"},
                            "description": "arrays 模式被测结果数组（例如 NPU 输出），长度须与 reference 一致",
                        },
                    },
                    "required": ["mode"],
                },
            )
        )

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        atol = float(inputs.get("atol", 1e-5))
        rtol = float(inputs.get("rtol", 1e-5))
        if not (0 <= atol <= 0.1 and 0 <= rtol <= 0.1):
            return {"success": False, "error": "atol / rtol 应在 0 到 0.1 之间"}
        formula = "abs(actual-reference) <= atol + rtol*abs(reference)"
        if inputs.get("mode") == "arrays":
            ref_list = inputs.get("reference") or []
            act_list = inputs.get("actual") or []
            if not ref_list or len(ref_list) != len(act_list):
                return {"success": False, "error": "reference 与 actual 必须非空且长度一致"}
            ref = np.asarray(ref_list, dtype=np.float64)
            act = np.asarray(act_list, dtype=np.float64)
            finite = bool(np.all(np.isfinite(act)) and np.all(np.isfinite(ref)))
            delta = np.abs(act - ref)
            limit = atol + rtol * np.abs(ref)
            bad = np.where(~np.isfinite(act) | (delta > limit))[0]
            return {
                "success": True,
                "passed": bool(finite and len(bad) == 0),
                "mode": "arrays",
                "count": int(ref.size),
                "max_abs_error": float(delta.max()),
                "violation_count": int(len(bad)),
                "first_violation_indices": [int(i) for i in bad[:10]],
                "finite": finite,
                "atol": atol,
                "rtol": rtol,
                "formula": formula,
            }
        if inputs.get("mode") != "simulate":
            return {"success": False, "error": "mode 须为 simulate 或 arrays"}
        op = inputs.get("operator", "Add")
        n_max = int(inputs.get("elements", 8192))
        chunk = int(inputs.get("chunk", 0))
        if n_max <= 0 or n_max > 4_194_304 or chunk < 0:
            return {"success": False, "error": "elements 须在 1..4194304，chunk >= 0"}
        seed = 20261126
        rng = np.random.default_rng(seed)
        sizes = list(dict.fromkeys(
            [1, 7, 8, 15, 16, 31, 32, 33, 127, 255, 256, 257, 1023, 1024, 1025, n_max]
        ))
        cases = []
        passed = True
        for n in sizes:
            x = rng.uniform(-5, 5, n).astype(np.float32)
            y = rng.uniform(-5, 5, n).astype(np.float32)
            x[0] = 0.0
            if n > 1:
                x[1] = -0.0
            exp = reference(op, x, y)
            act = candidate(op, x, y, chunk)
            delta = np.abs(act.astype(np.float64) - exp)
            ok = bool(np.all(np.isfinite(act)) and np.all(delta <= atol + rtol * np.abs(exp)))
            passed &= ok
            cases.append({
                "elements": int(n),
                "passed": ok,
                "max_abs_error": float(delta.max()),
                "violations": int(np.count_nonzero(delta > atol + rtol * np.abs(exp))),
            })
        return {
            "success": True,
            "passed": passed,
            "mode": "simulate",
            "operator": op,
            "chunk": chunk,
            "case_count": len(cases),
            "cases": cases,
            "max_abs_error": max(c["max_abs_error"] for c in cases),
            "atol": atol,
            "rtol": rtol,
            "formula": formula,
            "source": "CPU NumPy FP32 candidate vs independent FP64 reference",
        }
