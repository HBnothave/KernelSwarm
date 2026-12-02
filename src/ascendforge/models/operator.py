"""核心领域模型（T2.1）：算子规格、张量规格、目标平台、Tiling 规划。"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class DType(str, Enum):
    FLOAT16 = "float16"
    FLOAT32 = "float32"
    BF16 = "bfloat16"
    INT8 = "int8"
    INT32 = "int32"
    UINT8 = "uint8"


_DTYPE_BYTES: dict[DType, int] = {
    DType.FLOAT16: 2,
    DType.FLOAT32: 4,
    DType.BF16: 2,
    DType.INT8: 1,
    DType.INT32: 4,
    DType.UINT8: 1,
}


class RunMode(str, Enum):
    DRY_RUN = "dry_run"
    REAL = "real"


class TensorSpec(BaseModel):
    """张量规格：名称 / 形状 / 数据类型 / 排布。"""

    name: str
    shape: list[int] = Field(default_factory=list)
    dtype: DType = DType.FLOAT16
    layout: str = "ND"

    @property
    def element_count(self) -> int:
        total = 1
        for d in self.shape:
            total *= max(d, 1)
        return total

    @property
    def nbytes(self) -> int:
        return self.element_count * _DTYPE_BYTES[self.dtype]


class TargetSpec(BaseModel):
    """目标平台规格：SoC / 核数 / UB 容量 / 架构。"""

    soc: str = "Ascend910B"
    core_num: int = Field(default=40, gt=0)
    ub_size_bytes: int = Field(default=192 * 1024, gt=0)
    arch: str = "dav-c220"

    @field_validator("soc")
    @classmethod
    def _soc_supported(cls, v: str) -> str:
        prefixes = ("Ascend910", "Ascend310", "Ascend310P")
        if not v.startswith(prefixes):
            raise ValueError(f"不支持的 SoC: {v}，期望前缀 {prefixes}")
        return v


class TilingPlan(BaseModel):
    """初始 Tiling 规划结果（spec 5.2.1-3）。"""

    block_dim: int = Field(gt=0)
    tile_num: int = Field(gt=0)
    ub_usage_bytes: int = Field(ge=0)
    ub_feasible: bool
    buffer_num: int = Field(default=2, ge=1)
    rationale: str = ""

    def explain(self) -> str:
        flag = "满足" if self.ub_feasible else "超出"
        return (
            f"block_dim={self.block_dim}, tile_num={self.tile_num}, "
            f"UB占用={self.ub_usage_bytes}B（{flag}约束）, buffer={self.buffer_num}"
        )


class OperatorSpec(BaseModel):
    """算子需求的结构化表示（spec 5.2.1-1）。"""

    name: str
    op_type: str = "elementwise"
    inputs: list[TensorSpec] = Field(default_factory=list)
    outputs: list[TensorSpec] = Field(default_factory=list)
    attrs: dict[str, str] = Field(default_factory=dict)
    tolerance: float = Field(default=1e-3, gt=0)
    description: str = ""
    confirmed: bool = False
    source: str = "natural_language"

    def signature(self) -> str:
        ins = ", ".join(f"{t.name}:{t.dtype.value}{t.shape}" for t in self.inputs)
        outs = ", ".join(f"{t.name}:{t.dtype.value}{t.shape}" for t in self.outputs)
        return f"{self.name}({ins}) -> ({outs})"