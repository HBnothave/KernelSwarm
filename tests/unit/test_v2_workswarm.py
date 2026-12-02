"""V2 WorkSwarm 与合规单元测试（T18.1）。"""

from __future__ import annotations

from ascendforge.domain.compliance_reporter import ComplianceReporter
from ascendforge.models.compliance import AdoptionState, ComplianceStatus
from ascendforge.orchestration.backend import BuiltinBackend, WorkSwarmAdapter
from ascendforge.config.settings import load_settings


def test_builtin_backend():
    b = BuiltinBackend()
    assert b.is_available()
    out = b.run(["a", "b"], None)
    assert out.status == "ok"


def test_workswarm_adapter_stub():
    s = load_settings()
    w = WorkSwarmAdapter(s)
    assert not w.is_available()
    out = w.run(["x"], None)
    assert out.status == "stub"
    assert "stub" in out.detail.lower() or "未确认" in out.detail


def test_workswarm_state_not_adopted():
    s = load_settings()
    w = WorkSwarmAdapter(s)
    assert w.detect_backend() == AdoptionState.NOT_ADOPTED_MIGRATABLE


def test_migration_plan_stages():
    s = load_settings()
    w = WorkSwarmAdapter(s)
    plan = w.build_migration_plan()
    assert len(plan.stages) == 5
    assert plan.stages[0].phase == 0  # 阶段 0 保留 builtin


def test_compliance_assess_all_four():
    cr = ComplianceReporter(materials_dir="materials")
    r = cr.assess_compliance()
    assert len(r) == 4
    assert {a.requirement_id for a in r} == {"R1", "R2", "R3", "R4"}


def test_compliance_render_report():
    cr = ComplianceReporter(materials_dir="materials")
    report = cr.render_compliance_report()
    assert report.summary()
    assert report.workswarm_state == AdoptionState.NOT_ADOPTED_MIGRATABLE


def test_deliverable_entry_count():
    cr = ComplianceReporter(materials_dir="materials")
    entries = cr._check_deliverables()
    assert len(entries) == 14