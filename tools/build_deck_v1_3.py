"""Fill the official Chinese PPTX, preserving masters, theme and template artwork."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import zipfile

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'templates/openJiuwen智能体创意大赛模板.pptx'
OUT = ROOT / 'deliverables/v1.3-DEMO/DEMO-天空属于哈夫卡-算子蜂群KernelSwarm/presentation'
OUT.mkdir(parents=True, exist_ok=True)
P = Presentation(TEMPLATE)
INK = '243649'
RED = 'B60005'
BLUE = '1D6687'


def fill(shape, value, size=18, color=INK, bold=False):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(.05)
    tf.margin_right = Inches(.05)
    tf.margin_top = Inches(.02)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, line in enumerate(value.split('\n')):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.text = line
        para.space_after = Pt(10)
        para.font.name = 'Microsoft YaHei'
        para.font.size = Pt(size)
        para.font.bold = bold
        para.font.italic = False
        para.font.color.rgb = RGBColor.from_string(color)


def box(s, value, x, y, w, h, size=18, color=INK, bold=False):
    sh = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill(sh, value, size, color, bold)
    return sh


def note(s, text):
    s.notes_slide.notes_text_frame.text = text


def clone_page(title):
    src = P.slides[3]  # The official blank demo page: title + branded layout/footer.
    s = P.slides.add_slide(src.slide_layout)
    for sh in list(s.shapes):
        sh._element.getparent().remove(sh._element)
    s.shapes._spTree.insert_element_before(deepcopy(src.shapes[0]._element), 'p:extLst')
    # Source page has no image/chart relationships; artwork comes from its layout.
    fill(s.shapes[0], title, 27, RED, True)
    return s


def screenshot(s, name, x, y, w):
    s.shapes.add_picture(str(ROOT / '.build/screens' / name), Inches(x), Inches(y), width=Inches(w))


def heading(s, title, text, x, y, w=5.7):
    box(s, title, x, y, w, .42, 21, BLUE, True)
    box(s, text, x, y+.6, w, 1.75, 18)


def table(s, rows, widths, y=1.65):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(.55), Inches(y), Inches(12.1), Inches(.65*len(rows))).table
    for c, width in enumerate(widths):
        t.columns[c].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = t.cell(r,c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string('E5EFF4' if r==0 else ('F5F7F9' if r%2==0 else 'FFFFFF'))
            fill(cell, str(value), 17, INK, r==0)
            cell.margin_top = Inches(.13)
    return t


def main():
    s = P.slides[0]
    fill(s.shapes[0], '算子蜂群 KernelSwarm\n昇腾算子工程的证据驱动工作流', 29, '172D43', True)
    fill(s.shapes[1], '天空属于哈夫卡队 · Coding\n复赛 DEMO / 2026.12', 17)
    s.shapes[1].width = Inches(6.5)
    note(s, '基于官网中文模板制作。项目提供本地可运行网页、真实 openJiuwen Workflow 编排及独立 NPU 实测工程。Web 是交互入口，角色由规则和工具组件实现；当前没有接入真实大模型。')

    s = P.slides[1]
    fill(s.shapes[0], '算子蜂群 KernelSwarm', 27, RED, True)
    fill(s.shapes[1], '创意描述', 18, INK, True)
    fill(s.shapes[2], '所属主题', 18, INK, True)
    fill(s.shapes[3], '应用场景', 18, INK, True)
    sh=s.shapes[7];sh.left=Inches(.7);sh.top=Inches(1.85);sh.width=Inches(5.35);sh.height=Inches(3.25)
    fill(sh, '面向昇腾算子开发，将需求规格、仓库依据、设计确认、工程生成、数值校验和性能实测串成可接续流程。\n每项结果保留环境、候选配置、原始采样与文件摘要。失败停在精度门禁，成功任务可导出工程并沉淀经验。', 20)
    fill(s.shapes[8], 'Coding · 算子工程与自动化验证', 18, BLUE, True)
    sh=s.shapes[9];sh.left=Inches(6.65);sh.top=Inches(1.85);sh.width=Inches(5.95);sh.height=Inches(4.4)
    fill(sh, '目标用户：昇腾算子工程师、ISV 与高校开发者。\n使用场景：新算子原型、正确性回归、候选比较和工程交接。\n需求痛点：工具分散、基线不清、日志难复现。\n预期价值：减少手工整理与重复验证；收益需在后续试点中测量。', 20)
    fill(s.shapes[10], 'AI 辅助开发', 10, '78848C')
    note(s, '遵循模板要求，填写创意描述、所属主题和应用场景。目标用户和痛点属于产品定位，尚无付费客户、规模访谈或节时统计，不把预期价值表述为已验证收益。')

    s = P.slides[2]
    fill(s.shapes[0], '方案详情：围绕正确性与证据交付编排', 27, RED, True)
    fill(s.shapes[5], '方案详情', 18, INK, True)
    sh=s.shapes[9];sh.left=Inches(.55);sh.top=Inches(1.9);sh.width=Inches(12.0);sh.height=Inches(1.85)
    fill(sh,'规格 → 仓库先验 → 设计确认 → 实现 → 验证 → 候选比较 → 交付\nopenJiuwen Workflow 负责阶段编排；本地工具完成计算、校验、检索与归档。\n失败保留现场并停止后续采纳；成功产物附原始数据与 SHA-256 清单。',20)
    fill(s.shapes[4], '方案优势',18,INK,True)
    sh=s.shapes[8];sh.top=Inches(4.8);sh.height=Inches(1.65)
    fill(sh,'输入、基线与运行来源明确。\n支持审批、取消、恢复和工程下载。\nCPU / NPU 结果分别展示与核对。',19)
    fill(s.shapes[6],'技术依赖与实现边界',18,INK,True)
    s.shapes[6].width=Inches(5.6)
    sh=s.shapes[7];sh.top=Inches(4.8);sh.height=Inches(1.65)
    fill(sh,'openJiuwen 0.1.21 · NumPy · CANN\n910B4 / CANN 9.2.1；A3 / CANN 9.3.0\n当前采用领域规则与固定工具流程。',19)
    note(s,'实际使用 Workflow、WorkflowComponent、WorkflowCard、Start、End 与 create_workflow_session。七个命名角色是领域职责划分，不是七个大模型 Agent。NPU 为独立脚本编译运行后导入的记录，网页任务不自动调度远程 NPU。')

    s=P.slides[3]
    fill(s.shapes[0], 'DEMO：输入需求，确认设计，导出结果',27,RED,True)
    fill(s.shapes[1],'',18)
    screenshot(s,'v1_2_home.jpg',.4,1.35,9.0)
    box(s,'① 输入需求\nAdd / ReLU / GELU\nFP32 与张量形状\n\n② 确认后执行\n查看轨迹、校验与候选\n\n③ 导出工程\n下载源码、结果与清单',9.7,1.6,3.0,4.7,19)
    note(s,'展示实际运行的 v1.2 页面。仅增加克制的聚光灯、磨砂材质和点击涟漪，提供动效开关；没有磁吸位移或光标拖尾。点击位置稳定。CPU 工具运行无需模型和 NPU。')

    s=clone_page('从任务输入到可审计的执行轨迹')
    screenshot(s,'v1_2_workflow.jpg',.4,1.35,9.0)
    box(s,'持久化任务状态\n人工审批后执行\n精度通过才比较性能\n原始采样全部保留\n任务产物隔离下载',9.7,1.7,3.0,3.3,20)
    note(s,'示例来自真实 CPU Add 任务，不展示 CPU 加速作为 NPU 结论。完成后生成 spec、repository_references、precision、benchmark、REPORT 和 experience 等产物。状态和事件写入任务目录，可从检查点接续。')

    s=clone_page('正确性门禁：先判断能否采纳，再比较速度')
    heading(s,'独立参考计算','FP64 参考与 FP32 候选比较。\n检查非对齐尾块、负数、零值和随机输入。\n混合容差：atol + rtol × |reference|。',.6,1.55)
    heading(s,'故障注入验证','向尾部输出注入误差，观察门禁拦截。\n失败任务保留诊断，不进入性能采纳。\n失败结果不会写入成功经验。',6.85,1.55)
    box(s,'验证覆盖受支持语义与有限输入分布，不声称穷尽所有浮点极端情形。GELU 为 tanh 近似；其 NPU 内核尚未实现。',.6,5.1,12.0,1.1,20,BLUE)
    note(s,'当前规则工作流遇到精度失败即停止，不声称具备任意代码自动修复能力。故障注入是门禁测试，不作为真实大模型推理或自主诊断成功案例。')

    s=clone_page('910B 与 A3：同一工程，两套实机记录')
    table(s,[['环境 / 算子','基线 µs','最佳 µs','边界回归'],['910B4 · Add','34.030','6.170','30 / 30'],['910B4 · ReLU','32.683','6.303','30 / 30'],['A3 · Add','33.724','7.372','30 / 30'],['A3 · ReLU','32.450','7.103','30 / 30']],[5.0,2.3,2.3,2.5])
    box(s,'基线：本项目 tile=1024 / 8 核 / 单缓冲；最佳：tile=4096 / 20 核 / 2 份缓冲。\n1,048,576 个 FP32 元素；ACL 设备事件计时，排除主机分配与数据传输。\n两边 CANN 版本不同，不计算跨芯片加速比，也不代表优于官方算子库。',.6,5.3,12.1,1.3,17,BLUE)
    note(s,'证据为 evidence/npu 四份 v2 JSON，源文件哈希与 evidence/npu_source_v2 一致。A3 运行时身份 Ascend910_9362。910B4 使用 CANN9.2.1，A3 使用 CANN9.3.0。每个候选5次预热、9组采样、每组20次串行执行；报告中位数。')

    s=clone_page('A3 实测记录：让原始数据可以追溯')
    screenshot(s,'v1_2_npu.jpg',.4,1.35,9.0)
    box(s,'保留设备与软件环境\n校验源码摘要\n展示原始候选数据\n按设备筛选\n比较前核对运行条件',9.7,1.65,3.0,3.6,20)
    note(s,'导入只证明记录内部一致，不是硬件可信认证。CPU网页任务和NPU独立脚本分别标注。实测记录均在2026年11月26日采集；不得将本地CPU实测和NPU性能混为一谈。')

    s=clone_page('CANN 依据：关联真实仓库与固定版本')
    screenshot(s,'v1_2_repositories.jpg',.4,1.35,9.0)
    box(s,'GitCode · Gitee · GitHub\n8 个仓库 / 24,734 路径\n固定 commit 与 blob 摘要\n任务自动保留检索引用\n\n当前检索范围为路径；\n外部代码不自动执行。',9.6,1.5,3.15,4.7,18)
    note(s,'覆盖 cann/ops-math、ops-nn、ops-transformer、asc-devkit，Gitee ascend/ascendc-api-adv 与 samples，GitHub Ascend/samples 与 pytorch。停止维护的仓库显式标注历史参考。路径命中不代表全文理解、版本兼容或已经适配目标芯片。')

    s=clone_page('交付与复现：四项材料，两个运行入口')
    heading(s,'快速体验','Windows：解压后启动 KernelSwarm.exe。\n源码版：Python 3.11–3.13 + NumPy。\nopenJiuwen SDK 版：安装锁定的 0.1.21。',.6,1.55)
    heading(s,'材料齐备','可运行 DEMO 与独立 NPU 工程。\n小于 3 分钟的中文讲解视频。\n官方模板答辩 PPT 与项目技术报告。',6.85,1.55)
    box(s,'免安装版采用 builtin 编排；源码 SDK 版执行实际 openJiuwen Workflow。\n本地服务仅监听 127.0.0.1，默认不暴露公网。密钥与个人登录态不进入提交包。',.6,5.0,12.0,1.25,20,BLUE)
    note(s,'此页介绍可复现入口。便携版与源码版都实际运行NumPy工具；SDK版使用真实工作流接口。上板需匹配Linux/CANN环境，不能在普通Windows CPU上复现设备时延。')

    s=clone_page('场景价值：先解决工程交接，再验证效率收益')
    heading(s,'落地切入点','高校算子教学：保存每次实验的输入与结果。\nISV 迁移试验：统一规格、验收与性能记录。\n小团队交接：用工程和证据减少信息遗漏。',.6,1.55)
    heading(s,'商业验证计划','邀请实际开发团队使用同一任务对照。\n记录人工整理时长、复现成功率和返工次数。\n以试点结果决定团队工具或服务的收费方式。',6.85,1.55)
    box(s,'当前没有付费客户或经验证的节时比例；不以设备微基准推导商业收益。',.6,5.1,12.0,1.0,21,BLUE)
    note(s,'业务价值为可检验的产品假设。先通过真实任务试点验证，不编造客户、收入、市场份额或工程效率数据。')

    s=clone_page('当前能力与下一步：扩展能力，保留验证约束')
    table(s,[['已完成','下一步'],['受支持算子工作流、审批、验证与归档','更多算子与动态工具选择'],['910B / A3 独立编译与实测证据','授权环境中的任务调度与回传'],['固定版本仓库路径与引用留档','兼容性核对、代码片段与来源审查'],['规则与工具执行；无需模型配置','预留模型策略接口，按需接入与验证']],[6.05,6.05])
    box(s,'官网未明确强制大模型；作品仍须围绕 Agent 展开。当前不宣称七个角色独立推理、通用代码自修复或自动远程上板。',.6,5.45,12.0,1.0,19,BLUE)
    note(s,'模型接入是可选增强，不作为官网硬性要求表述。官网赛事介绍及参赛FAQ Q17推荐WorkSwarm但非强制，赛题详情要求说明所用openJiuwen能力。材料真实说明范围，最终评判以组委会为准。')

    s=clone_page('openJiuwen 生态使用：Workflow 在核心链路中执行')
    heading(s,'审批前图','''spec → prior → design
三个角色实际调用规格、检索与设计函数。
人工确认后再进入下一段。''',.6,1.55,5.9)
    heading(s,'审批后图','''implement → verify → optimize → deliver
验证失败则停止，优化与交付不执行。''',6.85,1.55,5.9)
    box(s,'''浏览器 → /api/tasks → TaskStore → core.run
→ openJiuwen Workflow（审批前 3 节点） → 人工确认 → openJiuwen Workflow（审批后 4 节点） → 回执''',.6,3.6,12.1,1.0,19,BLUE)
    box(s,'''实际组件：Workflow · WorkflowCard · WorkflowComponent · Start · End · create_workflow_session（0.1.21）
回执：workflow_receipts.json / evidence/validation/openjiuwen_integration.json
未使用 WorkSwarm、A2A 或 SDK Memory；未安装 SDK 时回退 builtin，并在界面明确标注。''',.6,5.0,12.1,1.45,18,BLUE)
    note(s,'生态使用评审重点是组件是否在核心业务链路中发挥实际作用。本项目的两段图由 openJiuwen Workflow 执行，回执随任务保存；SDK 回退路径也在界面显示，不把 builtin 说成 SDK。')

    s=clone_page('生态贡献：精度门禁 Skill 与社区协作')
    heading(s,'Ascend Operator Gate','''独立 Skill：规格 JSON + 候选 Python
→ FP64 参考 + 边界用例
→ 通过/失败 JSON 报告
覆盖 1 / 7 / 8 / … / 1025 等尾块规模；4 项测试通过。''',.6,1.55,6.0)
    heading(s,'社区 issue / PR','''bug-fix 与 feature 的复现、修复和测试流程已纳入计划；
链接在提交后写入 ecosystem_report.md。
不以文档代替可运行能力。''',6.9,1.55,5.8)
    box(s,'''pass:true   cases:16   failed:0   max_abs:2.38e-07''',.6,4.05,6.1,.5,15,INK)
    box(s,'''资产位置：仓库 ecosystem/ascend-op-gate（源码、示例、测试）。
贡献要求：原创 · 通用 · 可用 · 完整 · 可复用；依赖 NumPy（BSD-3-Clause）。''',.6,4.95,12.1,1.15,18,BLUE)
    note(s,'该 Skill 与具体项目解耦，不依赖 openJiuwen SDK 或昇腾硬件；任何 NumPy 逐元素候选都可使用。未完成的 issue/PR 不会写成已合并；提交后补充真实链接。')

    s=clone_page('团队介绍：天空属于哈夫卡')
    heading(s,'团队','''openJiuwen 智能体创新大赛 · Coding 方向
队伍：天空属于哈夫卡（1/5）
队长：hbnothave''',.6,1.55,5.9)
    heading(s,'分工与致谢','''算子与 CANN 工程、后端工作流、前端界面与材料由队长完成。
感谢 openJiuwen 社区与评委的反馈。''',6.85,1.55,5.9)
    box(s,'''算子与 NPU 工程
规格、参考计算、Ascend C
Add / ReLU 实机验证''',.6,3.75,3.75,1.35,17,BLUE)
    box(s,'''工作流与验证
openJiuwen 两段图
审批、精度门禁、恢复''',4.55,3.75,3.75,1.35,17,BLUE)
    box(s,'''前端与材料
黑白玻璃界面
视频、PPT、文档与证据''',8.5,3.75,3.75,1.35,17,BLUE)
    box(s,'本项目为原创实现；未使用他人作品或未授权代码。第三方组件与许可见仓库 THIRD_PARTY_NOTICES。',.6,5.35,12.1,1.0,19,BLUE)
    note(s,'团队信息以官网“我的团队”页面为准，当前为 1/5，不虚构成员或分工。')

    # Discard only template instruction/reference slides 5 and 6; retain its end artwork.
    original_end = P.slides._sldIdLst[6]
    for idx in (5,4):
        el=P.slides._sldIdLst[idx];P.part.drop_rel(el.rId);P.slides._sldIdLst.remove(el)
    P.slides._sldIdLst.remove(original_end)
    P.slides._sldIdLst.append(original_end)
    # Desired order: content 1-9, ecosystem usage/contribution, delivery/value/roadmap, team, end.
    ids=list(P.slides._sldIdLst)
    order=ids[:9]+ids[12:14]+ids[9:12]+ids[14:15]+ids[15:]
    for el in list(P.slides._sldIdLst):
        P.slides._sldIdLst.remove(el)
    for el in order:
        P.slides._sldIdLst.append(el)
    end=P.slides[-1]
    box(end,'天空属于哈夫卡队 · 算子蜂群 KernelSwarm',.65,5.45,12,.5,21,BLUE)
    note(end,'感谢评委。可现场演示一条成功任务、一条精度失败任务，以及A3的原始实机证据。')
    target=OUT/'defense.pptx'
    P.save(target)
    # python-pptx normalizes XML serialization. Keep the source master/theme bytes.
    with zipfile.ZipFile(TEMPLATE) as a, zipfile.ZipFile(target) as b:
        preserved={n:a.read(n) for n in a.namelist() if n.startswith(('ppt/theme/','ppt/slideMasters/'))}
        members=[(x,b.read(x.filename)) for x in b.infolist()]
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as b:
        for info,data in members:b.writestr(info,preserved.get(info.filename,data))
    with zipfile.ZipFile(TEMPLATE) as a, zipfile.ZipFile(target) as b:
        retained=[n for n in a.namelist() if n.startswith(('ppt/theme/','ppt/slideMasters/'))]
        assert all(a.read(n)==b.read(n) for n in retained)
    result={'file':str(target),'slides':len(P.slides),'template':str(TEMPLATE),'template_sha256':hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(),'masters_and_theme_preserved':True,'editable':True}
    (OUT.parent/'官方模板使用记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
