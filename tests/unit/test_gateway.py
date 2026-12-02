"""网关、配置、记忆、材料映射的单元测试（T11.1）。"""

from __future__ import annotations

from ascendforge.config.settings import load_settings
from ascendforge.domain.bilingual_field_map import BilingualFieldMap
from ascendforge.domain.positioning import default_positioning
from ascendforge.domain.template_schema import TemplateSchemaLoader
from ascendforge.gateway.cann_tool_gateway import CannToolGateway
from ascendforge.gateway.command_runner import CommandRunner
from ascendforge.gateway.redaction import Redactor
from ascendforge.memory.experience_kb import ExperienceKB
from ascendforge.models.task import ExperienceEntry


def test_command_runner_allowlist(settings):
    runner = CommandRunner(allowlist=settings.exec.allowlist, dry_run=True)
    assert runner.is_allowed(["msopgen", "-t", "Add"])
    assert not runner.is_allowed(["rm", "-rf", "/"])
    blocked = runner.run(["evil", "x"])
    assert blocked.blocked


def test_gateway_dry_run(settings):
    gw = CannToolGateway(settings=settings)
    for tool in ("msopgen", "compiler", "msopst", "msprof", "aoe", "atc"):
        res = gw.invoke_cann_tool(tool, ["-t", "Add"])
        assert res.ok, tool
    assert gw.invoke_cann_tool("unknown_tool", []).status == "blocked"


def test_gateway_deterministic(settings):
    gw = CannToolGateway(settings=settings)
    a = gw.invoke_cann_tool("msprof", ["-t", "Add"])
    b = gw.invoke_cann_tool("msprof", ["-t", "Add"])
    assert a.data == b.data


def test_redaction():
    r = Redactor(patterns=["AK", "SK"])
    out = r.redact("password=secret123 token=abcd")
    assert "secret123" not in out
    assert "abcd" not in out


def test_experience_kb(tmp_path):
    kb = ExperienceKB(path=tmp_path / "exp.json")
    kb.record_experience(ExperienceEntry(key="UB 溢出", solution="减小 tile"))
    hits = kb.recall_experience("UB 溢出")
    assert hits and hits[0].hits >= 1
    assert kb.size() == 1


def test_field_map_consistency():
    fm = BilingualFieldMap.build()
    assert len(fm.keys()) == 9
    assert fm.consistency_check() == []


def test_positioning_cohesion():
    pos = default_positioning()
    check = pos.check_cohesion()
    assert check.passed
    assert check.connections >= 3


def test_settings_load_and_warnings(settings):
    assert settings.run.mode in ("dry_run", "real")
    assert settings.exec.timeout > 0
    assert isinstance(settings.warnings, list)