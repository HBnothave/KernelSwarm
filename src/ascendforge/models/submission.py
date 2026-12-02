"""参赛作品与评审对齐模型（T2.4，spec 6.1）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ScenarioElements(BaseModel):
    """应用场景五要素（spec 5.7.1-4）。"""

    target_user: str = ""
    scenario: str = ""
    pain_points: str = ""
    potential_needs: str = ""
    impact: str = ""


class ScoringAlignment(BaseModel):
    """单一评审维度的对齐情况（spec 5.7.1-9）。"""

    dimension: str
    aligned: bool
    evidence: str = ""
    improvement: str = ""


class SubmissionPortfolio(BaseModel):
    """参赛作品档案（spec 6.1，与赛题提交清单一一对应）。"""

    title_cn: str = ""
    title_en: str = ""
    description_cn: str = ""          # ≤500 字
    theme: str = ""                    # 办公/Coding/科研/设备互联
    scenario: ScenarioElements = Field(default_factory=ScenarioElements)
    plan_details: str = ""             # 核心能力
    plan_advantages: str = ""
    technical_dependencies: str = ""
    demo_form: str = ""
    openjiuwen_usage: list[str] = Field(default_factory=list)
    scoring: list[ScoringAlignment] = Field(default_factory=list)

    def description_length(self) -> int:
        return len(self.description_cn)

    def within_description_limit(self, limit: int = 500) -> bool:
        return self.description_length() <= limit