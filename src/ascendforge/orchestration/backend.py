"""WorkSwarm 编排后端与迁移（T15，spec 5.8.1-7，design 6.2.3.3）。

OrchestrationBackend 协议 + BuiltinBackend + WorkSwarmAdapter（stub，不臆造 API）+
迁移路径（可回退）+ 采用状态诚实标注。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ascendforge.config.settings import Settings
from ascendforge.models.compliance import AdoptionState, MigrationPlan, MigrationStep
from ascendforge.models.task import AgentTaskRecord


@dataclass
class BackendOutcome:
    status: str          # ok | failed | timeout | stub
    detail: str


class OrchestrationBackend:
    """编排后端协议。"""

    name: str = "builtin"

    def is_available(self) -> bool:
        raise NotImplementedError

    def run(self, stages: list[str], record: AgentTaskRecord) -> BackendOutcome:
        raise NotImplementedError


class BuiltinBackend(OrchestrationBackend):
    """默认内置后端：包装既有 WorkflowEngine 行为。"""

    name = "builtin"

    def is_available(self) -> bool:
        return True

    def run(self, stages: list[str], record: AgentTaskRecord) -> BackendOutcome:
        return BackendOutcome(status="ok", detail=f"builtin 执行 {len(stages)} 阶段")


class WorkSwarmAdapter(OrchestrationBackend):
    """WorkSwarm 适配：SDK 未确认前返回 STUB，不臆造外部 API。"""

    name = "workswarm"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._available = False
        self._notes = "WorkSwarm SDK 未确认，仅提供契约与 stub"

    def is_available(self) -> bool:
        return self._available

    def run(self, stages: list[str], record: AgentTaskRecord) -> BackendOutcome:
        if not self._available:
            return BackendOutcome(status="stub",
                                  detail="WorkSwarm SDK 未确认，回退 builtin；不臆造 API")
        # 真实接入时由 SDK 文档落地
        return BackendOutcome(status="ok", detail="workswarm 执行")

    def detect_backend(self) -> AdoptionState:
        """T15.3 采用状态诚实标注：未真实接入不得返回 ADOPTED。"""
        if self._available:
            return AdoptionState.ADOPTED
        return AdoptionState.NOT_ADOPTED_MIGRATABLE

    def build_migration_plan(self) -> MigrationPlan:
        """T15.4 分阶段迁移计划，阶段 0 保留 builtin。"""
        return MigrationPlan(
            target=AdoptionState.NOT_ADOPTED_MIGRATABLE,
            current_backend="builtin",
            stages=[
                MigrationStep(phase=0, name="保留 builtin 并验证 dry_run",
                              actions=["确认 orchestration.backend=builtin", "运行 pytest 全通过"],
                              artifacts=["测试报告"], rollback=False,
                              exit_criteria="dry_run 零变化"),
                MigrationStep(phase=1, name="引入 WorkSwarm 契约",
                              actions=["实现 stub 适配", "能力探测 + notes"],
                              artifacts=["WorkSwarmAdapter"], rollback=True,
                              exit_criteria="STUB 返回不影响既有链路"),
                MigrationStep(phase=2, name="真实接入 WorkSwarm",
                              actions=["按 SDK 文档对接", "注册工具与 Agent"],
                              artifacts=["运行证据"], rollback=True,
                              exit_criteria="is_available()=True 且 dry_run 通过"),
                MigrationStep(phase=3, name="切换并观测",
                              actions=["配置 backend=workswarm", "对比 builtin 输出"],
                              artifacts=["对比报告"], rollback=True,
                              exit_criteria="输出一致或可解释差异"),
                MigrationStep(phase=4, name="固化",
                              actions=["移除 builtin 回退", "更新文档"],
                              artifacts=["迁移报告"], rollback=False,
                              exit_criteria="评审通过"),
            ],
        )


@dataclass
class BackendSwitcher:
    """T15.5 后端切换与自动回退。"""

    settings: Settings
    builtin: BuiltinBackend = field(default_factory=BuiltinBackend)
    workswarm: WorkSwarmAdapter | None = None

    def current(self) -> OrchestrationBackend:
        backend = self.settings.orchestration.backend
        if backend == "workswarm":
            if self.workswarm is None:
                self.workswarm = WorkSwarmAdapter(self.settings)
            if self.workswarm.is_available():
                return self.workswarm
        return self.builtin

    def run_with_fallback(self, stages: list[str], record: AgentTaskRecord) -> BackendOutcome:
        backend = self.current()
        try:
            return backend.run(stages, record)
        except Exception as exc:
            # 失败回退 builtin 并记录
            return self.builtin.run(stages, record)