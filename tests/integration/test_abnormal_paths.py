"""异常路径回归测试（T11.6，spec 5.2.3/5.3.3/5.4.3/5.6.3）。"""

from __future__ import annotations

from ascendforge.domain.performance_tuner import PerformanceTuner
from ascendforge.domain.semantic_analyzer import SemanticAnalyzer
from ascendforge.gateway.cann_tool_gateway import CannToolGateway
from ascendforge.interaction.demo_fallback import DemoFallback
from ascendforge.models.performance import BottleneckType, TuningBudget, TuningReport
from ascendforge.models.task import NodeStatus
from ascendforge.orchestration.orchestrator_agent import OrchestratorAgent


def test_abnormal_ambiguous_input(tmp_path, settings):
    agent = OrchestratorAgent(settings=settings, workspace_root=str(tmp_path / "ws"))
    rec = agent.run_operator_pipeline("同时做 add 和 mul 的算子 [8,8]")  # 缺形状/歧义
    assert rec.status_of("understand") == NodeStatus.FAILED


def test_tuning_no_improvement_message(settings):
    tuner = PerformanceTuner(CannToolGateway(settings=settings))
    report = TuningReport(operator="Add", workload_kind="real_shape",
                          baseline_total_us=0.0, best_total_us=0.0,
                          reproducible_cmds=["msprof"], improved=False)
    msg = tuner.interpret_no_improvement(report)
    assert "环境问题" in msg or "边界" in msg


def test_demo_fallback_on_dry_run(settings):
    fb = DemoFallback(settings)
    should, reason = fb.should_fallback()
    assert should is True
    assert "回放" in reason or "dry_run" in reason
    replay = fb.replay()
    assert "steps" in replay