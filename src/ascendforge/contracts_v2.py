"""V2 扩展契约签名（T12.4，design 2.2.2 组六/七/八/九）。

集中定义新增接口，返回类型为 T12.1–T12.3 模型，禁止字符串字典传参。
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ascendforge.models.compliance import (
    ComplianceReport, MigrationPlan, RequirementAssessment,
)
from ascendforge.models.demo import DemoAsset, Storyboard
from ascendforge.models.evidence import (
    EvidencePackage, ReproCommandSet, RunEvidence,
)
from ascendforge.models.project import OperatorProject
from ascendforge.models.task import AgentTaskRecord


# === 组六：演示资产生成 ===
@runtime_checkable
class StoryboardBuilder(Protocol):
    def build_storyboard(self, script_path: str, stages: list[str]) -> Storyboard: ...


@runtime_checkable
class DemoRecorder(Protocol):
    def record_demo(self, storyboard: Storyboard, trace: AgentTaskRecord) -> DemoAsset: ...

    def dump_replay(self, asset: DemoAsset, storyboard: Storyboard) -> str: ...


# === 组七：佐证材料包 ===
@runtime_checkable
class CodeInventoryCollector(Protocol):
    def collect_code_inventory(self, src_root: str) -> "CodeInventory": ...  # type: ignore[name-defined]


@runtime_checkable
class CodeEvidenceCapturer(Protocol):
    def capture_code_excerpts(self, inventory: "CodeInventory") -> list["CodeArtifact"]: ...  # type: ignore[name-defined]


@runtime_checkable
class RunEvidenceCapturer(Protocol):
    def capture_run_evidence(self, project: OperatorProject) -> list[RunEvidence]: ...


@runtime_checkable
class ReproCommandBuilder(Protocol):
    def build_repro_commands(self) -> ReproCommandSet: ...


@runtime_checkable
class EvidencePackager(Protocol):
    def pack_evidence(self, out_dir: str) -> EvidencePackage: ...


# === 组八：WorkSwarm 编排后端（实验） ===
@runtime_checkable
class OrchestrationBackend(Protocol):
    name: str

    def is_available(self) -> bool: ...

    def run(self, stages: list[str], record: AgentTaskRecord) -> "BackendOutcome": ...  # type: ignore[name-defined]


@runtime_checkable
class WorkSwarmAdapter(Protocol):
    def detect_backend(self) -> "AdoptionState": ...  # type: ignore[name-defined]

    def build_migration_plan(self) -> MigrationPlan: ...


# === 组九：合规自检 ===
@runtime_checkable
class ComplianceAssessor(Protocol):
    def assess_compliance(self) -> list[RequirementAssessment]: ...

    def render_compliance_report(self) -> ComplianceReport: ...


class BackendOutcome(Protocol):
    """编排后端执行的统一返回结构。"""

    status: str          # ok | failed | timeout | stub
    detail: str