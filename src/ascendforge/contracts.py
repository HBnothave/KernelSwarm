"""接口契约签名集（T2.5）。

集中定义 design 2.2.2 中的全部稳定接口，供各模块实现与编排层依赖。
统一以强类型签名约束，接口间不传字符串字典。
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ascendforge.models.operator import OperatorSpec, TargetSpec, TilingPlan
from ascendforge.models.performance import (
    PerformanceReport,
    TuningBudget,
    TuningReport,
    WorkloadSpec,
)
from ascendforge.models.project import CompileResult, OperatorProject, PrecisionResult
from ascendforge.models.submission import ScoringAlignment, SubmissionPortfolio
from ascendforge.models.task import AgentTaskRecord, ExperienceEntry


@runtime_checkable
class OperatorUnderstander(Protocol):
    def parse_operator_semantics(self, raw_input: str, source: str) -> OperatorSpec: ...

    def plan_tiling(self, spec: OperatorSpec, target: TargetSpec) -> TilingPlan: ...


@runtime_checkable
class ProjectBuilder(Protocol):
    def generate_operator_project(
        self, spec: OperatorSpec, target: TargetSpec, workspace_root: str
    ) -> OperatorProject: ...


@runtime_checkable
class Verifier(Protocol):
    def compile_operator_project(self, project: OperatorProject) -> CompileResult: ...

    def run_precision_verification(self, project: OperatorProject) -> PrecisionResult: ...


@runtime_checkable
class PerformanceEngine(Protocol):
    def collect_performance(
        self, project: OperatorProject, workload: WorkloadSpec
    ) -> PerformanceReport: ...

    def auto_tune_operator(
        self, project: OperatorProject, budget: TuningBudget
    ) -> TuningReport: ...


@runtime_checkable
class Orchestrator(Protocol):
    def run_operator_pipeline(self, goal: str) -> AgentTaskRecord: ...

    def get_pipeline_status(self, task_id: str) -> AgentTaskRecord | None: ...


@runtime_checkable
class MemoryStore(Protocol):
    def recall_experience(self, key: str) -> list[ExperienceEntry]: ...

    def record_experience(self, entry: ExperienceEntry) -> None: ...


@runtime_checkable
class CannToolInvoker(Protocol):
    def invoke_cann_tool(self, tool: str, args: list[str]) -> "ToolResult": ...


@runtime_checkable
class MaterialGenerator(Protocol):
    def generate_submission_materials(self, portfolio: SubmissionPortfolio) -> list[str]: ...

    def run_scoring_self_check(self, portfolio: SubmissionPortfolio) -> list[ScoringAlignment]: ...


class ToolResult(Protocol):
    """CANN 工具调用的统一返回结构（design 2.2.2 组四）。"""

    tool: str
    status: str          # ok | failed | timeout | blocked
    data: dict[str, object]
    raw_log: str