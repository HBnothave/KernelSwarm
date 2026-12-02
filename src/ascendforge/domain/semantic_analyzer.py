"""算子语义解析（T5.1–T5.3、T5.7，spec 5.2）。

统一抽取三类输入（自然语言 / 参考实现片段 / 对标算子行为说明）为结构化
`OperatorSpec`；歧义返回候选解释、不合法指出具体项，均不生成工程；
`confirmed=True` 才允许进入工程生成。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ascendforge.models.operator import DType, OperatorSpec, TensorSpec

_OP_KEYWORDS: dict[str, str] = {
    "add": "elementwise", "sub": "elementwise", "mul": "elementwise",
    "div": "elementwise", "abs": "elementwise", "relu": "activation",
    "sigmoid": "activation", "tanh": "activation", "exp": "activation",
    "softmax": "softmax", "matmul": "matmul", "batched_matmul": "matmul",
    "reduce": "reduce", "sum": "reduce", "mean": "reduce", "max": "reduce",
}

_DTYPE_KEYWORDS: dict[str, DType] = {
    "fp16": DType.FLOAT16, "float16": DType.FLOAT16, "half": DType.FLOAT16,
    "bf16": DType.BF16, "bfloat16": DType.BF16,
    "fp32": DType.FLOAT32, "float32": DType.FLOAT32, "float": DType.FLOAT32,
    "int8": DType.INT8, "int32": DType.INT32, "uint8": DType.UINT8,
}

_SHAPE_RE = re.compile(r"(\[[\d,\s]+\]|\d+\s*[x×]\s*\d+(?:\s*[x×]\s*\d+)*)")
_NAME_RE = re.compile(r"(?:算子|operator|op)?\s*[:：]?\s*([A-Za-z_][A-Za-z0-9_]*)")


@dataclass
class SemanticParseResult:
    spec: OperatorSpec
    ambiguous: bool = False
    unsupported: list[str] = field(default_factory=list)
    candidates: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return (not self.ambiguous) and (not self.unsupported)


def _parse_shape(text: str) -> list[int]:
    m = _SHAPE_RE.search(text)
    if not m:
        return []
    raw = m.group(1).replace("×", "x")
    if raw.startswith("["):
        nums = re.findall(r"\d+", raw)
    else:
        nums = re.findall(r"\d+", raw)
    return [int(n) for n in nums]


def _parse_dtype(text: str) -> DType | None:
    low = text.lower()
    for kw, dt in _DTYPE_KEYWORDS.items():
        if kw in low:
            return dt
    return None


class SemanticAnalyzer:
    """三类输入的统一语义解析器（spec 5.2.1-1/4）。"""

    def parse_operator_semantics(self, raw_input: str, source: str = "natural_language") -> SemanticParseResult:
        text = raw_input.strip()
        low = text.lower()
        unsupported: list[str] = []

        op_type = "elementwise"
        op_name = ""
        for kw, kind in _OP_KEYWORDS.items():
            if re.search(rf"\b{kw}\b", low):
                op_type, op_name = kind, kw.capitalize()
                break
        if not op_name:
            m = _NAME_RE.search(text)
            op_name = m.group(1).capitalize() if m else ""

        shape = _parse_shape(text)
        dtype = _parse_dtype(text)
        if dtype is None:
            dtype = DType.FLOAT16  # 默认精度

        # 不合法项检测
        if not op_name:
            unsupported.append("无法识别算子名称")
        if not shape:
            unsupported.append("无法识别张量形状（如 [8,1024] 或 8x1024）")

        tol = 1e-3
        tm = re.search(r"(?:atol|rtol|容差|tolerance)\s*[=:：]?\s*([0-9.eE-]+)", text)
        if tm:
            try:
                tol = max(float(tm.group(1)), 1e-9)
            except ValueError:
                unsupported.append("容差格式非法")

        inputs = [
            TensorSpec(name="x", shape=shape, dtype=dtype),
            TensorSpec(name="y", shape=shape, dtype=dtype),
        ]
        outputs = [TensorSpec(name="z", shape=shape, dtype=dtype)]
        if op_type in ("activation", "softmax", "reduce"):
            inputs = [TensorSpec(name="x", shape=shape, dtype=dtype)]
            outputs = [TensorSpec(name="y", shape=shape, dtype=dtype)]

        spec = OperatorSpec(
            name=op_name or "Unknown", op_type=op_type, inputs=inputs, outputs=outputs,
            tolerance=tol, description=text[:200], source=source, confirmed=False,
        )

        ambiguous = False
        candidates: list[str] = []
        if op_type == "elementwise" and low.count("add") and low.count("mul"):
            ambiguous = True
            candidates = ["按 Add 处理", "按 Mul 处理"]
        return SemanticParseResult(spec=spec, ambiguous=ambiguous,
                                   unsupported=unsupported, candidates=candidates)


def confirm_spec(result: SemanticParseResult) -> OperatorSpec:
    """人工确认点（spec 5.2.1-5/6）：仅在解析无阻断项时允许确认。"""
    if not result.ok:
        raise ValueError(f"存在歧义或不合法项，不能确认：{result.unsupported or result.candidates}")
    result.spec.confirmed = True
    return result.spec