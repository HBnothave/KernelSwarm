"""核心领域逻辑单元测试（T11.1）。"""

from __future__ import annotations

import pytest

from ascendforge.domain.bottleneck_analyzer import BottleneckAnalyzer
from ascendforge.domain.diagnosis import DiagnosisEngine
from ascendforge.domain.semantic_analyzer import SemanticAnalyzer, confirm_spec
from ascendforge.domain.tiling_planner import TilingPlanner
from ascendforge.models.operator import DType, OperatorSpec, TargetSpec, TensorSpec
from ascendforge.models.performance import (
    BottleneckType,
    PerformanceReport,
    TuningReport,
    WorkloadSpec,
)
from ascendforge.models.project import CompileResult, CompileStatus, ErrorBucket


def test_semantic_parse_add_ok():
    res = SemanticAnalyzer().parse_operator_semantics("实现一个 Add 算子，输入 [8,1024] fp16")
    assert res.ok
    assert res.spec.name == "Add"
    assert res.spec.op_type == "elementwise"
    assert len(res.spec.inputs) == 2 and len(res.spec.outputs) == 1
    assert res.spec.inputs[0].dtype == DType.FLOAT16
    assert res.spec.inputs[0].shape == [8, 1024]


def test_semantic_parse_missing_shape_unsupported():
    res = SemanticAnalyzer().parse_operator_semantics("实现一个 Add 算子")
    assert not res.ok
    assert "无法识别张量形状（如 [8,1024] 或 8x1024）" in res.unsupported
    with pytest.raises(ValueError):
        confirm_spec(res)


def test_confirm_requires_ok():
    res = SemanticAnalyzer().parse_operator_semantics("relu 输入 8x1024 fp16")
    spec = confirm_spec(res)
    assert spec.confirmed is True


def test_tiling_feasible_small():
    spec = OperatorSpec(name="Add",
                        inputs=[TensorSpec(name="x", shape=[8, 1024])],
                        outputs=[TensorSpec(name="z", shape=[8, 1024])])
    plan = TilingPlanner().plan_tiling(spec, TargetSpec())
    assert plan.ub_feasible
    assert plan.ub_usage_bytes <= TargetSpec().ub_size_bytes


def test_tiling_infeasible_large():
    spec = OperatorSpec(name="Big",
                        inputs=[TensorSpec(name="x", shape=[1, 10_000_000])],
                        outputs=[TensorSpec(name="z", shape=[1, 10_000_000])])
    # UB 小到单个元素（2B）双缓冲都放不下 -> 不可行
    plan = TilingPlanner().plan_tiling(spec, TargetSpec(ub_size_bytes=3))
    assert not plan.ub_feasible


def test_diagnosis_operator_error():
    diag = DiagnosisEngine().diagnose(CompileResult(status=CompileStatus.FAILED,
                                                    log="error: tiling param invalid"))
    assert diag.bucket == ErrorBucket.OPERATOR_ERROR
    assert diag.has_actionable()


def test_diagnosis_env_error():
    diag = DiagnosisEngine().diagnose(CompileResult(status=CompileStatus.FAILED,
                                                    log="ccec: command not found"))
    assert diag.bucket == ErrorBucket.ENV_ERROR


def test_bottleneck_memory_bound():
    rep = PerformanceReport(operator="Add", workload=WorkloadSpec(),
                            total_time_us=100, aicore_time_us=30, mte_time_us=60)
    bucket, advice = BottleneckAnalyzer().analyze(rep)
    assert bucket == BottleneckType.MEMORY_BOUND
    assert advice


def test_tuning_report_requires_reproducible():
    with pytest.raises(Exception):
        TuningReport(operator="Add", workload_kind="real_shape",
                     baseline_total_us=100, best_total_us=80, reproducible_cmds=[])
    ok = TuningReport(operator="Add", workload_kind="real_shape",
                      baseline_total_us=100, best_total_us=80, reproducible_cmds=["msprof"])
    assert ok.improvement_pct == pytest.approx(20.0)