"""工程生命周期模型（T2.2）：算子工程、编译/精度结果、归因、快照差分。

支持工程 `version` 递增与多份编译/精度结果聚合、历史保留。
"""

from __future__ import annotations

import time
from enum import Enum

from pydantic import BaseModel, Field

from ascendforge.models.operator import OperatorSpec, TargetSpec, TilingPlan


class CompileStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class ErrorBucket(str, Enum):
    ENV_ERROR = "ENV_ERROR"
    OPERATOR_ERROR = "OPERATOR_ERROR"
    TOOL_TIMEOUT = "TOOL_TIMEOUT"
    UNKNOWN = "UNKNOWN"


class CompileResult(BaseModel):
    status: CompileStatus
    log: str = ""
    artifacts: list[str] = Field(default_factory=list)
    duration_ms: float = 0.0
    timestamp: float = Field(default_factory=time.time)


class Diagnosis(BaseModel):
    """编译报错归因结果（spec 5.3.1-2）。"""

    bucket: ErrorBucket = ErrorBucket.UNKNOWN
    root_cause: str = ""
    suggestions: list[str] = Field(default_factory=list)

    def has_actionable(self) -> bool:
        return bool(self.suggestions)


class PrecisionResult(BaseModel):
    """精度验证结果（spec 5.3.1-3）。"""

    passed: bool
    max_abs_error: float = 0.0
    max_rel_error: float = 0.0
    tolerance: float = 1e-3
    detail: str = ""
    timestamp: float = Field(default_factory=time.time)

    def reason_hint(self) -> str:
        if self.passed:
            return ""
        return "误差偏大：排查数据类型/累加顺序/边界处理（spec 5.3.3-2）"


class SnapshotDiff(BaseModel):
    """与上一版本的差异（spec 5.3.1-4）。"""

    from_version: int
    to_version: int
    precision_changed: bool = False
    compile_status_changed: bool = False
    summary: str = ""


class OperatorProject(BaseModel):
    """算子工程：承载规格、Tiling、多份编译/精度结果与版本历史。"""

    name: str
    version: int = 1
    spec: OperatorSpec
    target: TargetSpec = Field(default_factory=TargetSpec)
    tiling: TilingPlan | None = None
    root_dir: str = ""
    compile_results: list[CompileResult] = Field(default_factory=list)
    precision_results: list[PrecisionResult] = Field(default_factory=list)
    diagnoses: list[Diagnosis] = Field(default_factory=list)

    def add_compile_result(self, result: CompileResult) -> None:
        self.compile_results.append(result)

    def add_precision_result(self, result: PrecisionResult) -> None:
        self.precision_results.append(result)

    def latest_compile(self) -> CompileResult | None:
        return self.compile_results[-1] if self.compile_results else None

    def latest_precision(self) -> PrecisionResult | None:
        return self.precision_results[-1] if self.precision_results else None

    def bump_version(self) -> int:
        self.version += 1
        return self.version

    def diff_against(self, previous: "OperatorProject") -> SnapshotDiff:
        cur_prec = self.latest_precision()
        prev_prec = previous.latest_precision()
        cur_comp = self.latest_compile()
        prev_comp = previous.latest_compile()
        prec_changed = bool(
            cur_prec and prev_prec and cur_prec.passed != prev_prec.passed
        )
        comp_changed = bool(
            cur_comp and prev_comp and cur_comp.status != prev_comp.status
        )
        summary = (
            f"v{previous.version}->v{self.version}: "
            f"编译{'变化' if comp_changed else '不变'}, 精度{'变化' if prec_changed else '不变'}"
        )
        return SnapshotDiff(
            from_version=previous.version,
            to_version=self.version,
            precision_changed=prec_changed,
            compile_status_changed=comp_changed,
            summary=summary,
        )