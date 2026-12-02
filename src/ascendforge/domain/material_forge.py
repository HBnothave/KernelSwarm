"""参赛材料生成 `MaterialForge`（T10.4–T10.6/T10.8 + T17 V2 扩展，spec 5.7/5.8）。

生成作品名称（中英）、创意描述（中文≤500字）、应用场景五要素、方案详情/优势/技术依赖，
并一次产出中/英 PPTX、项目文档、DEMO 脚本、评审自检报告 + V2 增量（演示资产/佐证包/对照表）。
"""

from __future__ import annotations

from pathlib import Path

from ascendforge.domain.bilingual_field_map import CN_TEMPLATE, EN_TEMPLATE, BilingualFieldMap
from ascendforge.domain.compliance_reporter import ComplianceReporter
from ascendforge.domain.demo_recorder import DemoRecorder
from ascendforge.domain.evidence_packager import EvidencePackager
from ascendforge.domain.positioning import write_positioning
from ascendforge.domain.pptx_filler import PptxFiller
from ascendforge.domain.scoring_self_check import ScoringSelfCheck
from ascendforge.domain.template_schema import TemplateSchemaLoader
from ascendforge.gateway.capability_probe import probe_capabilities
from ascendforge.models.project import OperatorProject
from ascendforge.models.submission import ScenarioElements, SubmissionPortfolio
from ascendforge.orchestration.oj_usage import OJUsage
from ascendforge.config.settings import load_settings

DESCRIPTION_CN = (
    "昇腾算子工坊（AscendForge）是一个运行于 openJiuwen 的智能体，面向昇腾 CANN 生态的 "
    "AscendC 算子开发与性能调优。开发者只需用自然语言描述算子（如「实现一个 Add 算子，"
    "输入 [8,1024] fp16」），智能体即可自动理解需求、调用 msopgen 生成算子工程、注入 "
    "AscendC 约束模板产出 Kernel 与 Tiling 方案，随后用编译器与 msOpST 完成编译与精度"
    "验证，再用 msprof 采集性能并由 AOE 在预算内自动调优，最终输出可复现的调优报告。它把"
    "原本需要资深专家数小时的「开发-验证-调优」闭环压缩为一次对话式交互，显著降低国产"
    "异构算力的开发门槛。"
)

DESCRIPTION_EN = (
    "AscendForge is an openJiuwen agent for AscendC operator development and performance "
    "tuning on Huawei Ascend CANN. Developers describe an operator in natural language; the "
    "agent parses requirements, invokes msopgen to scaffold the project, injects AscendC "
    "constraints to produce kernel and tiling, compiles and verifies precision with msOpST, "
    "profiles with msprof, and auto-tunes via AOE within a budget, finally emitting a "
    "reproducible tuning report. It compresses an expert-level, hours-long "
    "develop-verify-tune loop into a single conversational interaction, lowering the barrier "
    "to heterogeneous computing."
)

SCENARIO_CN = (
    "面向人群：昇腾 CANN 算子开发者、模型迁移/部署工程师、AI 算法工程师。\n"
    "场景：新算子开发、开源算子向昇腾迁移、算子性能瓶颈定位与调优。\n"
    "痛点：AscendC 学习曲线陡峭，Tiling 与 UB 约束易错，编译报错难归因，性能调优依赖专家"
    "经验且重复试错。\n"
    "潜在需求：一句话描述即得到可编译、可验证的算子工程与调优建议。\n"
    "影响：把数小时到数天的专家工作压缩为分钟级对话闭环，加速国产算力模型落地。"
)

SCENARIO_EN = (
    "Users: Ascend CANN operator developers, model migration/deployment engineers, AI "
    "algorithm engineers.\n"
    "Scenarios: new operator development, migrating open-source operators to Ascend, "
    "bottleneck location and tuning.\n"
    "Pain points: steep AscendC learning curve, error-prone Tiling/UB constraints, "
    "hard-to-attribute compile errors, expert-dependent and repetitive tuning.\n"
    "Needs: a compilable, verifiable operator project and tuning advice from a one-line "
    "description.\n"
    "Impact: compress hours-to-days expert work into a minutes-long conversational loop, "
    "accelerating Ascend model delivery."
)

PLAN_CN = (
    "1) 算子需求理解：统一解析自然语言/公式/参考代码为结构化算子规格，确认后锁定。\n"
    "2) 工程生成：msopgen 生成工程骨架，注入 AscendC 约束模板产出 Kernel 与 UB 可行 Tiling。\n"
    "3) 编译与精度验证：调用编译器与 msOpST，输出根因归因与误差数据。\n"
    "4) 性能分析与自动调优：msprof 采集指标、瓶颈定位、AOE 预算内搜索最优配置并给出复现命令。\n"
    "5) 编排与协同：openJiuwen 工作流与多智能体分工，经验库沉淀复用。\n"
    "6) 材料生成：一键产出中英 PPTX、项目文档、DEMO 脚本与评审自检报告。"
)

PLAN_EN = (
    "1) Requirement understanding: parse NL/formula/reference code into a structured operator spec, "
    "locked after confirmation.\n"
    "2) Project generation: msopgen scaffolds the project; AscendC-constrained templates yield the "
    "kernel and a UB-feasible tiling plan.\n"
    "3) Compile & precision verification: invoke the compiler and msOpST; output root-cause diagnosis "
    "and error data.\n"
    "4) Performance analysis & auto-tuning: msprof metrics, bottleneck location, AOE budgeted search "
    "with reproducible commands.\n"
    "5) Orchestration: openJiuwen workflow and multi-agent division of labor, with an experience KB.\n"
    "6) Material generation: one-click CN/EN PPTX, project doc, DEMO script, and self-check report."
)

ADV_CN = (
    "相比人工开发或通用代码助手：深度绑定 CANN 官方工具链（msopgen/msOpST/msprof/AOE/atc），"
    "结果可执行、可验证；以「编译结果 + 精度数据 + 性能指标」为客观反馈而非纯文本建议；"
    "预算可设、可中断、可复现，贴近工程化落地。"
)

ADV_EN = (
    "Compared with manual work or generic code assistants: deeply bound to official CANN tools "
    "(msopgen/msOpST/msprof/AOE/atc), results are executable and verifiable; feedback is objective "
    "(compile result + precision data + performance metrics) rather than plain text; budget is "
    "configurable, interruptible and reproducible for engineering deployment."
)

DEP_CN = (
    "依赖 CANN 8.x 工具链（AscendC/msopgen/msOpST/msprof/AOE/atc）与 Ascend910B 目标平台；"
    "运行于 openJiuwen 编排底座，LLM 提供方可插拔。入选后在真实昇腾环境完成端到端验证，"
    "Demo 形式为 ≤3 分钟的对话式端到端演示（含环境不可用时的降级回放）。"
)

DEP_EN = (
    "Depends on the CANN 8.x toolchain (AscendC/msopgen/msOpST/msprof/AOE/atc) and the Ascend910B "
    "target; runs on the openJiuwen orchestration base with a pluggable LLM provider. After selection, "
    "we will run an end-to-end validation on real Ascend hardware; the DEMO is a <=3-minute "
    "conversational end-to-end demo (with fallback replay when the environment is unavailable)."
)

DEMO_CN = (
    "触发：对话式输入「实现一个 Add 算子，输入 [8,1024] fp16」。\n"
    "方式：在 openJiuwen 对话界面输入 → 确认点确认 → 自动执行。\n"
    "输出：算子工程目录、编译/精度结论、性能基线→最优对比、调优报告与复现命令。\n"
    "关键路径：描述算子 → 生成工程 → 编译验证 → 性能调优 → 结果报告，全程 ≤3 分钟；"
    "环境不可用时自动回放预生成结果。"
)

DEMO_EN = (
    "Trigger: conversational input 'implement an Add operator, input [8,1024] fp16'.\n"
    "How: type in the openJiuwen chat UI -> confirm at the checkpoint -> automatic execution.\n"
    "Output: operator project directory, compile/precision results, baseline-to-best performance "
    "comparison, tuning report and reproducible commands.\n"
    "Key path: describe -> generate -> compile/verify -> tune -> report, within 3 minutes; "
    "auto-replays pre-generated results when the environment is unavailable."
)


class MaterialForge:
    def __init__(self, templates_dir: str | Path = ".") -> None:
        self.templates_dir = Path(templates_dir)
        self.filler = PptxFiller()
        self.loader = TemplateSchemaLoader()
        self.checker = ScoringSelfCheck()
        self.oj_usage = OJUsage()

    # ---- T10.4 内容生成 ----
    def build_portfolio(self, lang: str = "cn") -> SubmissionPortfolio:
        usage = [f"{u['component']}：{u['capability']}" for u in self.oj_usage.list_usage()]
        if lang == "cn":
            p = SubmissionPortfolio(
                title_cn="昇腾算子工坊（AscendForge）—— 面向 CANN 的 AscendC 算子开发与自动调优智能体",
                title_en="AscendForge — An openJiuwen Agent for CANN AscendC Operator Development & Auto-Tuning",
                description_cn=DESCRIPTION_CN, theme="Coding（跨·科研）",
                scenario=ScenarioElements(
                    target_user="昇腾 CANN 算子开发者、模型迁移/部署工程师、AI 算法工程师",
                    scenario="新算子开发、开源算子向昇腾迁移、算子性能瓶颈定位与调优",
                    pain_points="AscendC 学习曲线陡峭，Tiling/UB 约束易错，编译报错难归因，调优依赖专家经验",
                    potential_needs="一句话描述即得到可编译、可验证的算子工程与调优建议",
                    impact="把数小时到数天的专家工作压缩为分钟级对话闭环，加速国产算力落地"),
                plan_details=PLAN_CN, plan_advantages=ADV_CN, technical_dependencies=DEP_CN,
                demo_form=DEMO_CN, openjiuwen_usage=usage,
            )
        else:
            p = SubmissionPortfolio(
                title_cn="AscendForge", title_en="AscendForge",
                description_cn=DESCRIPTION_EN, theme="Coding (cross Research)",
                scenario=ScenarioElements(
                    target_user="Ascend CANN operator developers, model migration/deployment engineers",
                    scenario="new operator development, migration to Ascend, bottleneck tuning",
                    pain_points="steep AscendC curve, error-prone Tiling/UB, hard attribution, expert-dependent tuning",
                    potential_needs="compilable/verifiable operator project from a one-line description",
                    impact="compress hours-to-days expert work into a minutes-long loop"),
                plan_details=PLAN_EN, plan_advantages=ADV_EN, technical_dependencies=DEP_EN,
                demo_form=DEMO_EN, openjiuwen_usage=usage,
            )
        p.scoring = self.checker.run_scoring_self_check(p)
        return p


    # ---- T10.8 + T17.1 汇总交付 ----
    def generate_submission_materials(self, workspace_root: str = "workspace",
                                      materials_dir: str = "materials",
                                      project: OperatorProject | None = None,
                                      include_v2: bool = True) -> list[str]:
        out_dir = Path(materials_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs: list[str] = []

        cn_portfolio = self.build_portfolio("cn")
        en_portfolio = self.build_portfolio("en")

        cn_tpl = self.templates_dir / CN_TEMPLATE
        en_tpl = self.templates_dir / EN_TEMPLATE

        if cn_tpl.exists():
            schema = self.loader.load_template_schema(cn_tpl)
            values = self._values_cn(cn_portfolio)
            outputs.append(self.filler.fill_and_export_pptx(
                cn_tpl, out_dir / "AscendForge_提交作品_中文.pptx", values, schema))
        if en_tpl.exists():
            schema = self.loader.load_template_schema(en_tpl)
            values = self._values_en(en_portfolio)
            outputs.append(self.filler.fill_and_export_pptx(
                en_tpl, out_dir / "AscendForge_Submission_EN.pptx", values, schema))

        outputs.append(write_positioning(out_dir))
        outputs.append(self._write_project_doc(cn_portfolio, out_dir))
        outputs.append(self._write_demo_script(out_dir))
        outputs.append(self._write_self_check(cn_portfolio, out_dir))

        # === V2 增量（T17.1）===
        if include_v2:
            settings = load_settings()
            cap = probe_capabilities(settings)
            # DEMO 演示资产
            rec = DemoRecorder(out_dir=str(out_dir / "demo"))
            try:
                sb = rec.build_storyboard(script_path=str(out_dir / "AscendForge_DEMO脚本.md"))
                trace = project or type("R", (), {"task_id": "v2-demo"})()
                asset = rec.record_demo(sb, trace, has_recording_tool=cap.recording_tool)
                replay = rec.dump_replay(asset, sb)
                outputs.append(asset.path or replay)
                outputs.append(replay)
            except Exception as e:
                outputs.append(f"[v2-skip] DemoRecorder: {e}")
            # 佐证材料包
            ep = EvidencePackager(out_dir=str(out_dir / "evidence"))
            try:
                inv = ep.collect_code_inventory(src_root="src/ascendforge")
                arts = ep.capture_code_excerpts(inv, has_screenshot=cap.screenshot_tool)
                run_ev = ep.capture_run_evidence(inv.items[0].version_fingerprint if inv.items else "a"*64)
                pkg = ep.pack_evidence(inv, arts, run_ev)
                outputs.append(pkg.inventory_path)
                outputs.append(pkg.repro_commands_path)
            except Exception as e:
                outputs.append(f"[v2-skip] EvidencePackager: {e}")
            # 符合性对照表
            try:
                cr = ComplianceReporter(materials_dir=str(out_dir))
                cr.render_compliance_report()
                outputs.append(str(out_dir / "AscendForge_参赛符合性报告.md"))
            except Exception as e:
                outputs.append(f"[v2-skip] ComplianceReporter: {e}")

        return outputs

    def _values_cn(self, p: SubmissionPortfolio) -> dict[str, str]:
        return {
            "title": "昇腾算子工坊（AscendForge）\nopenJiuwen 智能体创意大赛提交作品",
            "creative_name": "昇腾算子工坊 AscendForge",
            "description": p.description_cn,
            "theme": "Coding（跨·科研）",
            "scenario": SCENARIO_CN,
            "plan_details": PLAN_CN,
            "plan_advantages": ADV_CN,
            "technical_dependencies": DEP_CN,
            "demo": DEMO_CN,
        }

    def _values_en(self, p: SubmissionPortfolio) -> dict[str, str]:
        return {
            "title": "AscendForge\nopenJiuwen Creative Competition Submission",
            "creative_name": "AscendForge",
            "description": DESCRIPTION_EN,
            "theme": "Coding (cross Research)",
            "scenario": SCENARIO_EN,
            "plan_details": PLAN_EN,
            "plan_advantages": ADV_EN,
            "technical_dependencies": DEP_EN,
            "demo": DEMO_EN,
        }

    def _write_project_doc(self, p: SubmissionPortfolio, out_dir: Path) -> str:
        usage = "\n".join(f"- {u}" for u in p.openjiuwen_usage)
        doc = f"""# AscendForge 项目文档

## 一、作品名称
{p.title_cn}

## 二、项目简介
{p.description_cn}

## 三、应用场景说明
{SCENARIO_CN}

## 四、技术方案
### 4.1 核心能力
{p.plan_details}

### 4.2 方案优势
{p.plan_advantages}

### 4.3 技术依赖与架构
{p.technical_dependencies}

架构分层：openJiuwen 编排层 → 能力层（需求理解/工程生成/编译验证/性能调优/材料生成）
→ 工具适配层 → CANN 工具链网关（msopgen/msOpST/msprof/AOE/atc）。

### 4.4 关键流程
描述算子 → 生成工程 → 编译与精度验证 → 性能分析与自动调优 → 结果报告与材料生成。

## 五、openJiuwen 生态使用说明
{usage}

### 5.1 WorkSwarm（AgentOS）采用说明
**当前采用状态：未采用但可迁移（NOT_ADOPTED_MIGRATABLE）。**

已提供 `WorkSwarmAdapter`（stub，design 6.2.3.3）+ 分阶段迁移路径（阶段 0–4，可回退）：
- 阶段 0：保留 builtin 并验证 dry_run 零变化
- 阶段 1：引入 WorkSwarm 契约（stub 适配 + 能力探测）
- 阶段 2：真实接入 WorkSwarm（按 SDK 文档对接）
- 阶段 3：切换并观测（对比 builtin 输出）
- 阶段 4：固化（移除回退，更新文档）

**诚实标注**：全项目当前未使用 WorkSwarm，迁移取决于 WorkSwarm SDK/平台可用性；
未接入前材料表述为「未采用，已提供可迁移设计」，禁止虚报。

## 六、评审维度对齐
{chr(10).join(f"- {s.dimension}：{s.evidence}" for s in p.scoring)}
"""
        path = out_dir / "AscendForge_项目文档.md"
        path.write_text(doc, encoding="utf-8")
        return str(path)

    def _write_demo_script(self, out_dir: Path) -> str:
        script = """# AscendForge DEMO 视频脚本（≤3 分钟）

| 时间 | 画面 | 旁白/要点 |
| --- | --- | --- |
| 0:00-0:20 | 封面：AscendForge 作品名 | 一句话定位：面向 CANN 的 AscendC 算子开发与自动调优智能体 |
| 0:20-0:45 | 对话界面输入「实现一个 Add 算子，输入 [8,1024] fp16」 | 展示自然语言输入与确认点 |
| 0:45-1:20 | 自动生成算子工程目录（op_host/op_kernel/json） | 强调 msopgen 生成 + AscendC 约束模板注入 |
| 1:20-1:50 | 编译与精度验证结论 | 展示编译状态、max_abs_error 与容差 |
| 1:50-2:30 | 性能基线与 AOE 调优前后对比、瓶颈定位 | 展示提升百分比与瓶颈类型 |
| 2:30-2:50 | 调优报告与复现命令 | 强调可复现、预算可设 |
| 2:50-3:00 | 收尾：一键产出中英 PPTX/文档 | 赛事提交闭环 |

> 降级方案：真实环境不可用时自动回放预生成结果，演示不中断。
"""
        path = out_dir / "AscendForge_DEMO脚本.md"
        path.write_text(script, encoding="utf-8")
        return str(path)

    def _write_self_check(self, p: SubmissionPortfolio, out_dir: Path) -> str:
        path = out_dir / "AscendForge_评审自检报告.md"
        path.write_text(self.checker.to_markdown(p), encoding="utf-8")
        return str(path)