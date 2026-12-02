"""主编排智能体 `OrchestratorAgent`（T8.2/T8.4，spec 5.5.1-1/4、5.5.3-2）。

接收任务、制定计划、驱动「理解→生成→编译→验证→调优→报告」闭环，
汇总各节点结论，唯一对外角色；支持状态回调与断点恢复。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Callable

from ascendforge.config.settings import Settings, load_settings
from ascendforge.domain.bottleneck_analyzer import BottleneckAnalyzer
from ascendforge.domain.compile_verifier import CompileVerifier
from ascendforge.domain.diagnosis import DiagnosisEngine
from ascendforge.domain.material_forge import MaterialForge
from ascendforge.domain.performance_tuner import PerformanceTuner
from ascendforge.domain.project_generator import ProjectGenerator
from ascendforge.domain.semantic_analyzer import SemanticAnalyzer, confirm_spec
from ascendforge.domain.tiling_planner import TilingPlanner
from ascendforge.domain.workspace import Workspace
from ascendforge.gateway.cann_tool_gateway import CannToolGateway
from ascendforge.memory.experience_kb import ExperienceKB
from ascendforge.models.operator import TargetSpec
from ascendforge.models.performance import TuningBudget, WorkloadSpec
from ascendforge.models.project import OperatorProject
from ascendforge.models.task import AgentTaskRecord, NodeStatus, StageRecord
from ascendforge.orchestration.multi_agent_bus import MultiAgentBus
from ascendforge.orchestration.oj_adapter import OJAdapter
from ascendforge.orchestration.workflow_engine import WorkflowEngine
from ascendforge.orchestration.backend import BackendSwitcher

STAGES = ("understand", "generate", "compile", "verify", "tune", "report")


@dataclass
class OrchestratorAgent:
    settings: Settings = field(default_factory=load_settings)
    workspace_root: str = "workspace"
    materials_dir: str = "materials"
    templates_dir: str = "."
    on_stage: Callable[[str, NodeStatus], None] | None = None

    oj: OJAdapter = field(init=False)
    gateway: CannToolGateway = field(init=False)
    kb: ExperienceKB = field(init=False)
    workspace: Workspace = field(init=False)
    analyzer: SemanticAnalyzer = field(init=False)
    tiler: TilingPlanner = field(init=False)
    generator: ProjectGenerator = field(init=False)
    verifier: CompileVerifier = field(init=False)
    diagnosis: DiagnosisEngine = field(init=False)
    tuner: PerformanceTuner = field(init=False)
    bus: MultiAgentBus = field(init=False)
    material_forge: MaterialForge | None = None
    _tasks: dict[str, AgentTaskRecord] = field(default_factory=dict, init=False)
    _last_project: OperatorProject | None = field(default=None, init=False)
    _tuning_report: object | None = field(default=None, init=False)
    _backend_switcher: BackendSwitcher | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.oj = OJAdapter(settings=self.settings)
        self.gateway = CannToolGateway(settings=self.settings)
        self.kb = ExperienceKB()
        self.workspace = Workspace(self.workspace_root)
        self.analyzer = SemanticAnalyzer()
        self.tiler = TilingPlanner()
        self.generator = ProjectGenerator(self.gateway)
        self.verifier = CompileVerifier(self.gateway)
        self.diagnosis = DiagnosisEngine(llm=self.oj.llm, experience_kb=self.kb)
        self.tuner = PerformanceTuner(self.gateway, BottleneckAnalyzer())
        self.bus = MultiAgentBus()
        if self.material_forge is None:
            self.material_forge = MaterialForge(templates_dir=self.templates_dir)
        self._backend_switcher = BackendSwitcher(self.settings)
        self._wire_bus()

    def _wire_bus(self) -> None:
        self.bus.register("requirement", lambda ctx: {"status": "ok", "role": "requirement"})
        self.bus.register("codegen", lambda ctx: {"status": "ok", "role": "codegen"})
        self.bus.register("verification", lambda ctx: {"status": "ok", "role": "verification"})
        self.bus.register("tuning", lambda ctx: {"status": "ok", "role": "tuning"})
        self.bus.register("material", lambda ctx: {"status": "ok", "role": "material"})

    # ---- T8.4 驱动闭环 ----
    def run_operator_pipeline(self, goal: str, confirm: bool = True,
                              workload: WorkloadSpec | None = None) -> AgentTaskRecord:
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        record = AgentTaskRecord(task_id=task_id, goal=goal,
                                 stages=[StageRecord(name=n) for n in STAGES])
        self._tasks[task_id] = record
        self.bus.run_chain(["requirement", "codegen", "verification", "tuning"],
                           {"goal": goal})

        def understand(rec: AgentTaskRecord) -> bool:
            parsed = self.analyzer.parse_operator_semantics(goal)
            if not parsed.ok:
                rec.set_stage("understand", NodeStatus.FAILED,
                              f"解析失败: {parsed.unsupported}")
                return False
            spec = parsed.spec
            if confirm:
                spec = confirm_spec(parsed)
            self._spec = spec
            return True

        def generate(rec: AgentTaskRecord) -> bool:
            spec = getattr(self, "_spec", None)
            if spec is None:
                return False
            tiling = self.tiler.plan_tiling(spec, TargetSpec(soc=self.settings.target.soc))
            project = self.generator.generate_operator_project(
                spec, TargetSpec(soc=self.settings.target.soc), self.workspace_root, tiling
            )
            self._last_project = project
            self.workspace.save(project)
            return True

        def compile_stage(rec: AgentTaskRecord) -> bool:
            project = self._last_project
            if project is None:
                return False
            result = self.verifier.compile_operator_project(project)
            project.add_compile_result(result)
            if result.status.value != "success":
                diag = self.diagnosis.diagnose(result)
                project.diagnoses.append(diag)
                rec.set_stage("compile", NodeStatus.FAILED, diag.root_cause)
                return False
            return True

        def verify(rec: AgentTaskRecord) -> bool:
            project = self._last_project
            if project is None:
                return False
            result = self.verifier.run_precision_verification(project)
            project.add_precision_result(result)
            self.workspace.save(project)
            return result.passed

        def tune(rec: AgentTaskRecord) -> bool:
            project = self._last_project
            if project is None:
                return False
            budget = TuningBudget(max_iters=self.settings.tuning.budget,
                                  strategies=self.settings.tuning.strategies)
            report = self.tuner.auto_tune_operator(project, budget)
            self._tuning_report = report
            return True

        def report(rec: AgentTaskRecord) -> bool:
            if self.material_forge is None or self._last_project is None:
                return True  # 无材料模块时视为完成
            self.material_forge.generate_submission_materials(
                workspace_root=self.workspace_root, materials_dir=self.materials_dir,
                project=self._last_project,
            )
            return True

        engine = WorkflowEngine(on_stage=self.on_stage)
        for name, fn in (("understand", understand), ("generate", generate),
                         ("compile", compile_stage), ("verify", verify),
                         ("tune", tune), ("report", report)):
            engine.add_stage(name, fn)
        return engine.run(record)

    def get_pipeline_status(self, task_id: str) -> AgentTaskRecord | None:
        return self._tasks.get(task_id)

    @property
    def last_project(self) -> OperatorProject | None:
        return self._last_project
    @property
    def last_tuning_report(self):  # type: ignore[no-untyped-def]
        return getattr(self, "_tuning_report", None)
