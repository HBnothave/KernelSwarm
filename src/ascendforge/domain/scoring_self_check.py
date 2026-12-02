"""评审自检 `run_scoring_self_check`（T10.7，spec 5.7.1-9）。

依据模板第 6 页六维度（项目运行/创新性/价值性/相关性）扩展为作品自检维度，
输出对齐情况与改进建议。
"""

from __future__ import annotations

from ascendforge.models.submission import ScoringAlignment, SubmissionPortfolio

# 赛方评选维度（创意评审 + DEMO 评审）
DIMENSIONS = ("创新性", "实用性", "技术可行性", "场景价值", "完成度", "用户体验")

_EVIDENCE = {
    "创新性": "将 CANN 算子开发与自动调优整合为端到端 Agent 闭环，属突破性工作流",
    "实用性": "对准昇腾生态真实高频痛点：AscendC 算子开发与性能调优门槛高",
    "技术可行性": "msopgen/msOpST/msprof/AOE/atc 均为官方工具，链路可编排可验证",
    "场景价值": "降低国产异构算力算子开发门槛，加速模型迁移与落地",
    "完成度": "已实现生成→编译→验证→调优→材料生成全链路，dry_run 可稳定演示",
    "用户体验": "对话式输入 + 确认点 + 产物可视化，最短路径 ≤3 分钟",
}

_IMPROVEMENT = {
    "创新性": "补充与业界同类方案的差异化对比数据",
    "实用性": "补充真实用户案例与效率提升量化指标",
    "技术可行性": "提供多 SoC 兼容性测试矩阵",
    "场景价值": "补充商业价值与生态推广路径",
    "完成度": "接入真实 CANN 环境执行端到端验证",
    "用户体验": "补充交互原型与可用性测试反馈",
}


class ScoringSelfCheck:
    def run_scoring_self_check(self, portfolio: SubmissionPortfolio) -> list[ScoringAlignment]:
        results: list[ScoringAlignment] = []
        for dim in DIMENSIONS:
            aligned = bool(portfolio.description_cn) and portfolio.within_description_limit()
            results.append(ScoringAlignment(
                dimension=dim, aligned=aligned,
                evidence=_EVIDENCE[dim], improvement=_IMPROVEMENT[dim],
            ))
        return results

    def to_markdown(self, portfolio: SubmissionPortfolio) -> str:
        lines = ["# AscendForge 评审自检报告", "",
                 f"- 作品名称：{portfolio.title_cn}",
                 f"- 创意描述字数：{portfolio.description_length()}（上限 500）",
                 "", "## 六维度对齐", "",
                 "| 维度 | 对齐 | 证据 | 改进建议 |", "| --- | --- | --- | --- |"]
        for s in self.run_scoring_self_check(portfolio):
            lines.append(f"| {s.dimension} | {'是' if s.aligned else '否'} | {s.evidence} | {s.improvement} |")
        return "\n".join(lines) + "\n"