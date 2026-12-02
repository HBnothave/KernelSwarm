"""失败分类：环境问题 vs 算子问题（T4.4，spec 4.2-3）。

将工具失败归类为 ENV_ERROR / OPERATOR_ERROR / TOOL_TIMEOUT / UNKNOWN，并给出处置指引。
"""

from __future__ import annotations

from ascendforge.models.project import ErrorBucket

_ENV_PATTERNS = (
    "no such file", "not found", "command not found", "cannot open",
    "device", "driver", "ascend", "toolkit", "permission denied",
)
_OP_PATTERNS = (
    "tiling", "shape", "dtype", "data type", "compile error", "syntax",
    "ub", "buffer", "overflow", "out of range", "invalid parameter",
)


def classify_failure(stderr: str, exit_code: int = -1) -> tuple[ErrorBucket, str]:
    """返回 (错误分类, 处置指引)。"""
    text = (stderr or "").lower()
    if "timeout" in text or "timed out" in text:
        return ErrorBucket.TOOL_TIMEOUT, "增大 exec.timeout 或简化输入规模后重试"
    if any(p in text for p in _OP_PATTERNS):
        return ErrorBucket.OPERATOR_ERROR, "检查算子实现/ Tiling 参数/数据类型后重新生成"
    if any(p in text for p in _ENV_PATTERNS):
        return ErrorBucket.ENV_ERROR, "检查 CANN 环境变量、工具路径与设备可用性"
    if exit_code == 127:
        return ErrorBucket.ENV_ERROR, "目标工具未安装或不在 PATH 中"
    return ErrorBucket.UNKNOWN, "收集完整日志后交由 LLM 进一步归因（见 diagnosis 模块）"