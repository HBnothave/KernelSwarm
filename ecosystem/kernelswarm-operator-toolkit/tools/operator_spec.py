"""算子规格解析与校验工具：拒绝不支持的语义，输出可复算 JSON 契约。"""
from __future__ import annotations

import math
import re

from openjiuwen.core.foundation.tool import Tool, ToolCard


def parse_spec(goal: str, atol: float | None = None, rtol: float | None = None) -> dict:
    if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 2000:
        raise ValueError("goal 需为 1–2000 字的算子需求")
    low = goal.lower()
    ops = [name for name in ("add", "relu", "gelu") if re.search(r"\b" + name + r"\b", low)]
    if "相加" in goal or "加法" in goal:
        ops.append("add")
    ops = list(dict.fromkeys(ops))
    if len(ops) != 1:
        raise ValueError("仅支持单个 Add / ReLU / GELU，请在 goal 中明确选择一种算子")
    if re.search(r"\b(fp16|float16|bf16|bfloat16|int\d+)\b", low):
        raise ValueError("当前契约为 FP32；不支持 fp16 / bf16 / int 数据类型")
    if re.search(r"broadcast|广播|融合|fuse|softmax|matmul|reduce|梯度|backward|\b(mul|sub|div|sum|mean)\b", low):
        raise ValueError("不支持广播、融合、归约、矩阵乘或反向语义；仅支持等形状逐元素算子")
    match = re.search(r"\[([^\]]+)\]", goal)
    if match:
        raw = match.group(1)
        if not re.fullmatch(r"\s*\d+\s*(?:,\s*\d+\s*)*", raw):
            raise ValueError("形状须由正整数构成，例如 [8,1024]")
        shape = [int(s.strip()) for s in raw.split(",")]
    else:
        match = re.search(r"\b\d+(?:\s*[x×]\s*\d+)+\b", low)
        if not match:
            raise ValueError("请提供张量形状，例如 [8,1024] 或 1024x256")
        shape = [int(n) for n in re.split(r"\s*[x×]\s*", match.group())]
    if len(shape) > 6 or any(n <= 0 for n in shape) or math.prod(shape) > 4_194_304:
        raise ValueError("支持 1–6 维正整数形状，元素总数不超过 4,194,304")

    def tol_val(explicit, key, default):
        if explicit is not None:
            v = float(explicit)
        else:
            m = re.search(key + r"\s*[=:：]\s*([^\s,，]+)", low)
            v = float(m.group(1)) if m else default
        if not math.isfinite(v) or v < 0 or v > 0.1:
            raise ValueError(f"{key} 应在 0 到 0.1 之间")
        return v

    names = {"add": "Add", "relu": "ReLU", "gelu": "GELU"}
    return {
        "operator": names[ops[0]],
        "shape": shape,
        "dtype": "float32",
        "elements": math.prod(shape),
        "atol": tol_val(atol, "atol", 1e-5),
        "rtol": tol_val(rtol, "rtol", 1e-5),
        "semantics": "tanh approximation" if ops[0] == "gelu" else "elementwise, equal shape, no broadcasting",
        "seed": 20261126,
    }


class OperatorSpecValidator(Tool):
    """自然语言算子需求 → 受约束 spec JSON 的校验工具。"""

    def __init__(self) -> None:
        super().__init__(
            ToolCard(
                id="operator_spec_validator",
                name="operator_spec_validator",
                description=(
                    "将自然语言算子需求解析并校验为可复算的 spec JSON（算子、形状、dtype、atol、rtol、seed）。"
                    "明确拒绝广播、融合、矩阵乘、FP16/BF16、超大张量等越界需求。"
                    "当用户提出写一个算子或需要固定算子验收契约时调用。"
                ),
                input_params={
                    "type": "object",
                    "properties": {
                        "goal": {
                            "type": "string",
                            "description": "自然语言需求，如：实现一个 Add 算子，输入 [8,1024] fp32，atol=1e-5",
                        },
                        "atol": {"type": "number", "description": "可选覆盖绝对容差，0–0.1"},
                        "rtol": {"type": "number", "description": "可选覆盖相对容差，0–0.1"},
                    },
                    "required": ["goal"],
                },
            )
        )

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            spec = parse_spec(
                inputs.get("goal", ""),
                inputs.get("atol"),
                inputs.get("rtol"),
            )
            return {"success": True, "spec": spec}
        except (ValueError, TypeError) as exc:
            return {"success": False, "error": str(exc)}
