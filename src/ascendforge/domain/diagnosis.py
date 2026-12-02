"""编译报错归因（T6.2，spec 5.3.1-2）。

错误模式匹配优先，未命中交 LLM 解释，输出 `Diagnosis`（根因 + ≥1 条可操作建议）
并写入经验库（ExperienceKB）。
"""

from __future__ import annotations

from ascendforge.gateway.cann_tool_gateway import ToolResult
from ascendforge.models.project import CompileResult, CompileStatus, Diagnosis, ErrorBucket

_PATTERNS: list[tuple[str, ErrorBucket, str, str]] = [
    ("tiling", ErrorBucket.OPERATOR_ERROR, "Tiling 参数不合法",
     "调整 tile_num/block_dim 并校验 UB 容量约束"),
    ("ub", ErrorBucket.OPERATOR_ERROR, "UB 缓冲溢出",
     "减小单 tile 元素数或降低 double buffer 数量"),
    ("shape", ErrorBucket.OPERATOR_ERROR, "张量形状不匹配",
     "核对输入/输出 shape 与算子原型一致性"),
    ("dtype", ErrorBucket.OPERATOR_ERROR, "数据类型不受支持",
     "统一算子输入输出 dtype 或增加类型转换"),
    ("syntax", ErrorBucket.OPERATOR_ERROR, "Kernel 语法错误",
     "检查 AscendC API 用法与头文件引用"),
    ("no such file", ErrorBucket.ENV_ERROR, "缺少文件或路径错误",
     "检查 CANN 环境变量 ASCEND_HOME 与工具路径"),
    ("not found", ErrorBucket.ENV_ERROR, "命令或依赖缺失",
     "确认 CANN toolkit 安装与 PATH 配置"),
    ("permission", ErrorBucket.ENV_ERROR, "权限不足",
     "以正确权限运行并检查目录可写性"),
]


class DiagnosisEngine:
    def __init__(self, llm=None, experience_kb=None) -> None:  # type: ignore[no-untyped-def]
        self.llm = llm
        self.experience_kb = experience_kb

    def diagnose(self, result: CompileResult | ToolResult) -> Diagnosis:
        log = (result.log if isinstance(result, CompileResult) else result.raw_log) or ""
        low = log.lower()
        for kw, bucket, cause, fix in _PATTERNS:
            if kw in low:
                diag = Diagnosis(bucket=bucket, root_cause=cause, suggestions=[fix])
                self._persist(diag)
                return diag

        # 未命中：交 LLM 解释（失败时退化为通用建议）
        cause, fix = "未匹配到已知错误模式", "检视完整编译日志并对照 AscendC 约束逐项排查"
        if self.llm is not None:
            try:
                explanation = self.llm.generate(f"解释以下 CANN 编译错误并给出修复建议:\n{low[:800]}")
                if explanation:
                    cause = explanation.strip()[:200]
            except Exception:
                pass
        diag = Diagnosis(bucket=ErrorBucket.UNKNOWN, root_cause=cause, suggestions=[fix])
        self._persist(diag)
        return diag

    def _persist(self, diag: Diagnosis) -> None:
        if self.experience_kb is None:
            return
        self.experience_kb.record_experience(
            key=diag.root_cause, kind="diagnosis", solution="; ".join(diag.suggestions)
        )

    @staticmethod
    def success(result: CompileResult) -> bool:
        return result.status == CompileStatus.SUCCESS