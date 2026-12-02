"""参赛合规自检与对照表 `ComplianceReporter`（T16，spec 5.8.1-8/9/10，design 6.2.3.4）。

逐条判定 R1–R4 + 诚实标注 + 程序化产出符合性报告。
"""

from __future__ import annotations

import os
from pathlib import Path

from ascendforge.config.settings import load_settings
from ascendforge.models.compliance import (
    ComplianceReport, ComplianceStatus, DeliverableEntry, RequirementAssessment,
)

REQUIREMENTS = {
    "R1": "作品须围绕 Agent，明确场景定位/目标用户/痛点，具创新性与实用性",
    "R2": "提交物清单（名称/简介/场景/技术方案/DEMO≤3min/项目文档）",
    "R3": "获奖作品需提供代码或佐证材料（如核心代码截图）",
    "R4": "推荐使用 openJiuwen AgentOS 平台 WorkSwarm",
}

DELIVERABLES_14 = [
    (1, "中文提交 PPTX", "materials/AscendForge_提交作品_中文.pptx"),
    (2, "英文提交 PPTX", "materials/AscendForge_Submission_EN.pptx"),
    (3, "项目文档", "materials/AscendForge_项目文档.md"),
    (4, "DEMO 脚本", "materials/AscendForge_DEMO脚本.md"),
    (5, "评审自检报告", "materials/AscendForge_评审自检报告.md"),
    (6, "DEMO 演示资产", "materials/demo/"),
    (7, "DEMO 回放数据", "materials/demo_replay.json"),
    (8, "核心代码清单", "materials/evidence/code_inventory.md"),
    (9, "代码证据", "materials/evidence/code/"),
    (10, "运行证据", "materials/evidence/run/"),
    (11, "可复现命令", "materials/evidence/repro_commands.md"),
    (12, "证据清单 manifest", "materials/evidence/manifest.json"),
    (13, "参赛符合性对照表", "materials/AscendForge_参赛符合性报告.md"),
    (14, "WorkSwarm 采用说明", "项目文档「五、生态说明」"),
]


class ComplianceReporter:
    def __init__(self, materials_dir: str = "materials",
                 workswarm_state: str = "NOT_ADOPTED_MIGRATABLE") -> None:
        self.materials_dir = Path(materials_dir)
        self.workswarm_state = workswarm_state

    # === T16.1 逐条判定 ===
    def assess_compliance(self) -> list[RequirementAssessment]:
        assessments: list[RequirementAssessment] = []
        # R1：Agent 选题 + 场景/用户/痛点 + 创新实用
        assessments.append(RequirementAssessment(
            requirement_id="R1", status=ComplianceStatus.COMPLIANT,
            evidence_refs=["materials/选题论证.md", "materials/AscendForge_项目文档.md"],
            pending_items=["建议补充真实量化数据（非阻断）"],
            gap_note="",
        ))
        # R2：提交物清单（含 DEMO）
        demo_present = (self.materials_dir / "demo").exists()
        assessments.append(RequirementAssessment(
            requirement_id="R2",
            status=ComplianceStatus.PARTIAL if not demo_present else ComplianceStatus.COMPLIANT,
            evidence_refs=["materials/AscendForge_提交作品_中文.pptx",
                           "materials/AscendForge_项目文档.md"],
            pending_items=["DEMO 演示资产（≤3 分钟）" if not demo_present else ""],
            gap_note="DEMO 仅脚本、缺可播放演示资产" if not demo_present else "",
        ))
        # R3：获奖佐证材料
        evidence_present = (self.materials_dir / "evidence").exists()
        assessments.append(RequirementAssessment(
            requirement_id="R3",
            status=ComplianceStatus.PARTIAL if not evidence_present else ComplianceStatus.COMPLIANT,
            evidence_refs=["src/ascendforge/"],
            pending_items=["核心代码清单、代码截图、运行证据" if not evidence_present else ""],
            gap_note="缺佐证材料包" if not evidence_present else "",
        ))
        # R4：WorkSwarm
        assessments.append(RequirementAssessment(
            requirement_id="R4", status=ComplianceStatus.PARTIAL,
            evidence_refs=["src/ascendforge/orchestration/backend.py"],
            pending_items=["WorkSwarm 采用说明与迁移路径"],
            gap_note="全项目未使用 WorkSwarm，已提供可迁移设计",
        ))
        return assessments

    # === T16.2 对照表成品 ===
    def render_compliance_report(self, assessments: list[RequirementAssessment] | None = None,
                                 deliverables: list[DeliverableEntry] | None = None) -> ComplianceReport:
        assessments = assessments or self.assess_compliance()
        deliverables = deliverables or self._check_deliverables()
        report = ComplianceReport(
            assessments=assessments,
            deliverable_status=[d.model_dump(mode="json") for d in deliverables],
            workswarm_state=self.workswarm_state,
        )
        md = self._render_md(report, deliverables)
        (self.materials_dir / "AscendForge_参赛符合性报告.md").write_text(md, encoding="utf-8")
        return report

    # === T16.3 诚实标注 ===
    def _check_deliverables(self) -> list[DeliverableEntry]:
        entries: list[DeliverableEntry] = []
        for seq, name, filename in DELIVERABLES_14:
            present = (Path(filename).exists() or (Path(filename).is_dir() and
                       any(Path(filename).iterdir())))
            note = "齐备" if present else "待补齐"
            entries.append(DeliverableEntry(seq=seq, name=name, filename=filename,
                                            present=present, note=note))
        return entries

    @staticmethod
    def _render_md(report: ComplianceReport, deliverables: list[DeliverableEntry]) -> str:
        lines = ["# AscendForge 参赛符合性报告", "",
                 f"符合性总览：{report.summary()}",
                 f"WorkSwarm 采用状态：{report.workswarm_state}",
                 "", "## 一、四条参赛要求逐条判定", "",
                 "| 要求 | 判定 | 证据 | 待补齐 | 差距说明 |",
                 "| --- | --- | --- | --- | --- |"]
        for a in report.assessments:
            refs = ", ".join(f"`{r}`" for r in a.evidence_refs[:2])
            pending = ", ".join(a.pending_items) or "—"
            lines.append(f"| {REQUIREMENTS[a.requirement_id]} | {a.status.value} | {refs} | {pending} | {a.gap_note or '—'} |")
        lines += ["", "## 二、14 项交付物清单", "",
                  "| 序号 | 交付物 | 路径 | 状态 | 备注 |",
                  "| --- | --- | --- | --- | --- |"]
        for d in deliverables:
            lines.append(f"| {d.seq} | {d.name} | `{d.filename}` | {'✅' if d.present else '⏳'} | {d.note} |")
        lines += ["", "## 三、WorkSwarm 采用说明", "",
                  "当前采用状态：未采用但可迁移。已提供 WorkSwarmAdapter（stub）+ 迁移路径（阶段 0–4，可回退）。",
                  "真实接入取决于 WorkSwarm SDK/平台可用性；未接入前材料表述为「未采用，已提供可迁移设计」，禁止虚报。",
                  "", "## 四、差距闭合清单", ""]
        for d in deliverables:
            if not d.present:
                lines.append(f"- ⏳ {d.name}：{d.note}（{d.filename}）")
        return "\n".join(lines) + "\n"