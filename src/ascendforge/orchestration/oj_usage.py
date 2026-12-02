"""openJiuwen 组件使用清单（T8.6，spec 5.5.1-5）。

输出本作品所使用的 openJiuwen 组件/能力，供材料生成模块引用。
"""

from __future__ import annotations

OPENJIUWEN_USAGE: list[tuple[str, str]] = [
    ("Agent 编排（OrchestratorAgent）", "主控统一对外，制定计划并汇总各节点结论"),
    ("工作流引擎（Workflow）", "生成→编译→验证→调优→报告 的确定性编排与状态观测"),
    ("工具调用（Tool Calling）", "将 msopgen/msOpST/msprof/AOE/atc 封装为受控工具"),
    ("多智能体协作（Multi-Agent）", "需求解析/代码生成/验证/调优/材料子角色分工协作"),
    ("记忆与知识（Memory/Knowledge）", "经验库沉淀错误处置与瓶颈经验，命中即复用"),
    ("LLM 可插拔（Model Abstraction）", "支持替换底层模型提供方，隔离底座差异"),
]


class OJUsage:
    def list_usage(self) -> list[dict[str, str]]:
        return [{"component": c, "capability": d} for c, d in OPENJIUWEN_USAGE]

    def summary_lines(self) -> list[str]:
        return [f"{c}：{d}" for c, d in OPENJIUWEN_USAGE]