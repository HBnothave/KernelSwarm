"""V2 增量领域模型：合规与迁移类（T12.3，design 6.4.2）。

CapabilityReport / AdoptionState / MigrationPlan / RequirementAssessment /
ComplianceReport / DeliverableEntry。
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class AdoptionState(str, Enum):
    NOT_ADOPTED_MIGRATABLE = "NOT_ADOPTED_MIGRATABLE"
    ADOPTED = "ADOPTED"
    PARTIAL = "PARTIAL"


class ComplianceStatus(str, Enum):
    COMPLIANT = "compliant"
    PARTIAL = "partial"
    NON_COMPLIANT = "non_compliant"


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