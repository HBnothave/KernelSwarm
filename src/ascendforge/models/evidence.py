"""V2 增量领域模型：佐证材料、合规与迁移（T12.2–T12.3）。

佐证材料模型（spec 6.5）与合规/迁移模型（spec 5.8）。
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class EvidenceKind(str, Enum):
    SCREENSHOT = "screenshot"
    EXCERPT = "excerpt"


class AdoptionState(str, Enum):
    NOT_ADOPTED_MIGRATABLE = "NOT_ADOPTED_MIGRATABLE"
    ADOPTED = "ADOPTED"
    PARTIAL = "PARTIAL"


class ComplianceStatus(str, Enum):
    COMPLIANT = "compliant"
    PARTIAL = "partial"
    NON_COMPLIANT = "non_compliant"


class CodeInventoryItem(BaseModel):
    path: str
    category: str          # 编排入口 / CANN 工具网关 / 生成-验证-调优闭环
    summary: str
    version_fingerprint: str = ""   # SHA-256 64 位十六进制

    @field_validator("version_fingerprint")
    @classmethod
    def _sha256_hex(cls, v: str) -> str:
        if v and len(v) != 64:
            raise ValueError("version_fingerprint 必须为 64 位十六进制")
        return v


class CodeInventory(BaseModel):
    items: list[CodeInventoryItem]
    total_files: int = 0

    def __init__(self, **data) -> None:
        super().__init__(**data)
        self.total_files = len(self.items)


class CodeArtifact(BaseModel):
    kind: EvidenceKind
    path: str = ""
    file_line: str = ""
    fallback_note: str = ""


class RunEvidence(BaseModel):
    log_path: str = ""
    snapshot_path: str = ""
    version_fingerprint: str = ""
    command: str = ""


class ReproCommandSet(BaseModel):
    install: list[str] = Field(default_factory=list)
    test: list[str] = Field(default_factory=list)
    run: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    env_notes: str = ""


class EvidencePackage(BaseModel):
    inventory_path: str = ""
    evidence_dir: str = "materials/evidence"
    manifest_sha256: str = ""
    code_artifacts: list[CodeArtifact] = Field(default_factory=list)
    run_evidence: list[RunEvidence] = Field(default_factory=list)
    repro_commands_path: str = ""


class CapabilityReport(BaseModel):
    recording_tool: bool = False
    screenshot_tool: bool = False
    workswarm_sdk: bool = False
    command_allowlist: bool = False
    notes: str = ""


class MigrationStep(BaseModel):
    phase: int
    name: str
    actions: list[str] = Field(default_factory=list)
    artifacts: list[str] = Field(default_factory=list)
    rollback: bool = False
    exit_criteria: str = ""


class MigrationPlan(BaseModel):
    target: AdoptionState
    stages: list[MigrationStep] = Field(default_factory=list)
    current_backend: str = "builtin"


class RequirementAssessment(BaseModel):
    requirement_id: str
    status: ComplianceStatus
    evidence_refs: list[str] = Field(default_factory=list)
    pending_items: list[str] = Field(default_factory=list)
    gap_note: str = ""


class ComplianceReport(BaseModel):
    assessments: list[RequirementAssessment] = Field(default_factory=list)
    deliverable_status: list[dict] = Field(default_factory=list)
    workswarm_state: AdoptionState = AdoptionState.NOT_ADOPTED_MIGRATABLE

    def summary(self) -> str:
        counts = {c: 0 for c in ComplianceStatus}
        for a in self.assessments:
            counts[a.status] += 1
        return f"参赛符合性：符合 {counts[ComplianceStatus.COMPLIANT]} / 部分 {counts[ComplianceStatus.PARTIAL]} / 不符 {counts[ComplianceStatus.NON_COMPLIANT]}"


class DeliverableEntry(BaseModel):
    seq: int
    name: str
    filename: str
    present: bool
    note: str = ""