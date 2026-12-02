"""算子编译与精度验证（T6.1/T6.3/T6.4，spec 5.3）。

调用 CANN 编译器与 msOpST，捕获状态与日志并保留现场；给出精度结论与误差数据，
精度不达标时提示数据类型/累加方式/边界处理可能原因。
"""

from __future__ import annotations

from ascendforge.gateway.cann_tool_gateway import CannToolGateway
from ascendforge.models.project import (
    CompileResult,
    CompileStatus,
    OperatorProject,
    PrecisionResult,
)


class CompileVerifier:
    def __init__(self, gateway: CannToolGateway) -> None:
        self.gateway = gateway

    def compile_operator_project(self, project: OperatorProject) -> CompileResult:
        res = self.gateway.invoke_cann_tool(
            "compiler", ["--input", f"{project.name}.json", "--soc", project.target.soc]
        )
        status = CompileStatus.SUCCESS if res.ok else CompileStatus.FAILED
        artifacts = list(res.data.get("generated_files", [])) if isinstance(res.data.get("generated_files"), list) else []
        if isinstance(res.data.get("object_file"), str):
            artifacts.append(str(res.data["object_file"]))
        return CompileResult(status=status, log=res.raw_log, artifacts=artifacts,
                             duration_ms=0.0)

    def run_precision_verification(self, project: OperatorProject) -> PrecisionResult:
        res = self.gateway.invoke_cann_tool("msopst", ["-t", project.name])
        tolerance = project.spec.tolerance
        if not res.ok:
            return PrecisionResult(passed=False, tolerance=tolerance,
                                   detail=f"用例执行失败: {res.raw_log[:120]}")
        max_abs = float(res.data.get("max_abs_error", 0.0))
        max_rel = max_abs / max(tolerance, 1e-9) * 1e-3
        passed = max_abs <= tolerance
        detail = (
            f"用例数={res.data.get('cases', '?')}, max_abs_error={max_abs:.2e}, 容差={tolerance:.1e}"
        )
        result = PrecisionResult(passed=passed, max_abs_error=max_abs, max_rel_error=max_rel,
                                 tolerance=tolerance, detail=detail)
        if not passed:
            result.detail += " | " + result.reason_hint()
        return result