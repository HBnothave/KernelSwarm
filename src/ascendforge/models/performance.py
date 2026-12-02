"""性能与调优模型（T2.3）。

TuningReport 强制包含 `workload_kind` 与 `reproducible_cmds`（spec 6.3）。
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class BottleneckType(str, Enum):
    MEMORY_BOUND = "memory_bound"
    UB_LIMITED = "ub_limited"
    LOW_PARALLELISM = "low_parallelism"
    UNKNOWN = "unknown"


class WorkloadSpec(BaseModel):
    """验证负载类型（spec 5.4.1-4）。"""

    kind: str = "synthetic"          # synthetic | real_shape | memory_bound ...
    shape: list[int] = Field(default_factory=list)
    iterations: int = Field(default=10, ge=1)


class PerformanceReport(BaseModel):
    """性能采集报告（spec 5.4.1-1）。"""

    operator: str
    workload: WorkloadSpec
    total_time_us: float = 0.0
    aicore_time_us: float = 0.0
    aiv_time_us: float = 0.0
    mte_time_us: float = 0.0
    metrics: dict[str, float] = Field(default_factory=dict)

    @property
    def workload_kind(self) -> str:
        return self.workload.kind


class TuningBudget(BaseModel):
    """调优预算，显式可设（spec 4.1-3）。"""

    max_iters: int = Field(default=20, ge=0)
    time_budget_s: float = Field(default=300.0, gt=0)
    strategies: list[str] = Field(default_factory=lambda: ["tiling"])


class TuningCandidate(BaseModel):
    config: dict[str, float] = Field(default_factory=dict)
    total_time_us: float = 0.0
    feasible: bool = True


class TuningReport(BaseModel):
    """调优报告（spec 5.4.1-3/5、6.3）。"""

    operator: str
    workload_kind: str
    baseline_total_us: float
    best_total_us: float
    candidates: list[TuningCandidate] = Field(default_factory=list)
    bottleneck: BottleneckType = BottleneckType.UNKNOWN
    budget: TuningBudget = Field(default_factory=TuningBudget)
    reproducible_cmds: list[str] = Field(default_factory=list)
    improved: bool = False

    @model_validator(mode="after")
    def _require_reproducible(self) -> "TuningReport":
        if not self.workload_kind:
            raise ValueError("TuningReport 必须标注 workload_kind（spec 6.3）")
        if not self.reproducible_cmds:
            raise ValueError("TuningReport 必须包含 reproducible_cmds（spec 6.3）")
        return self

    @property
    def improvement_pct(self) -> float:
        if self.baseline_total_us <= 0:
            return 0.0
        return (self.baseline_total_us - self.best_total_us) / self.baseline_total_us * 100.0