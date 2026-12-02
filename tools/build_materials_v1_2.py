"""Generate the report, deployment guide and editable source documentation."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables/v1.2"
OUT.mkdir(parents=True, exist_ok=True)
SCREEN = ROOT / ".build/screens"
ADD = json.loads((ROOT / "evidence/npu/Add_910B_v2.json").read_text("utf-8"))
RELU = json.loads((ROOT / "evidence/npu/ReLU_910B_v2.json").read_text("utf-8"))

SECTIONS = [
    ("01  项目概述与本次交付", [
        "算子蜂群 KernelSwarm 面向昇腾算子工程师、ISV 与高校开发者，把算子需求、设计确认、数值验证、候选实测和工程交付组织为可接续的工作流。作品延续初赛的七角色蜂群设计，复赛以边界清楚、结果可复现的工程原型验证核心价值。",
        "本地交互路径支持 Add、ReLU、GELU 三种等形状 FP32 算子，其中 GELU 采用 tanh 近似。网页接收需求后完成规格、先验和设计，经人工确认继续生成、验证、调优与交付。所有 CPU 结果来自真实 NumPy 计算，不使用哈希数值或固定百分比模拟性能。",
        "独立 NPU 路径提供可运行的 Ascend C Add / ReLU 直调工程。已在 AtomGit Notebook 910B4 / CANN 9.2.1 和 CANNLab Ascend910_9362 / CANN 9.3.0 编译运行，每种算子比较四个配置，并对最佳候选运行 30 组边界回归。网页证据页读取已采集记录，和当前本地 CPU 任务分别展示。",
        "本次交付包含源代码与启动器、中文演示视频、可编辑答辩 PPTX、技术报告 PDF / Markdown、部署说明、原始 NPU 证据及对应源文件。初赛备份不被覆盖，新增实现位于 src/kernelswarm。",
    ]),
    ("02  用户场景与操作流程", [
        "典型用户需要完成一个自定义 Add 算子：输入“实现一个 Add 算子，输入 [8,1024] fp32”，设置 1–4 个 CPU 候选预算，启动蜂群。规格组件检查算子、形状、数据类型与容差，遇到不支持的广播、融合、矩阵乘法或非 FP32 输入时拒绝继续。",
        "先验组件检索同算子、同数据类型、同设备类别的历史成功配置；设计组件给出分块、对齐与尾块约束。人工确认面板显示规格和执行范围，拒绝后任务停止。确认后生成参考计算与 NPU 工程，完成精度门禁，再对候选逐一采样比较。",
        "用户可查看结构化事件、打开规格和精度 JSON、下载工程与 SHA-256 清单。任务状态原子写入磁盘，重启后可继续待确认任务，运行中断任务可从最近完成阶段恢复。取消保留已有证据，不把取消或失败任务记为成功经验。",
        "故障演示使用明确标注的“注入尾块错误”选项：对候选末尾元素增加 0.25。FP64 参考计算识别该偏差后，验证阶段失败，优化与交付阶段不执行，不写入可复用经验。该故障注入只用于本地 CPU 测试路径。",
    ]),
    ("03  系统架构与 openJiuwen 接入", [
        "交互层采用静态 Web 页面与 Python HTTP 服务，默认仅监听 127.0.0.1。工作台展示七阶段进度、人工确认、事件轨迹、规格、产物和任务历史；另设 NPU 证据页及技能与经验页。",
        "编排层使用 openJiuwen 0.1.21 的公开 Workflow、WorkflowComponent、Start、End 和 create_workflow_session API。确认前的图包含 spec / prior / design 三个节点，确认后的图包含 implement / verify / optimize / deliver 四个节点。每个角色组件实际调用对应工程函数，SDK 管理节点连接和执行传播，回执保存在 workflow_receipts.json。",
        "人工确认与跨进程持久化由项目自己的 TaskStore 实现。SDK 的 workflow session 与项目磁盘检查点职责独立，不把本地 JSON 存储声称为 SDK 的长期 Memory。安装失败或未安装 SDK 时，工作流可使用显式标注的 builtin 执行器，界面显示实际后端。SDK 运行报错会记录失败，不会静默伪装成成功。",
        "本版本的“Agent”是具有明确输入、输出和验证职责的领域工具组件，当前由规则与数值程序执行，不依赖外部大模型。WorkSwarm、A2A、LLM 自主代码生成、上下文压缩、跨设备实时蜂群与自动 PR 均为后续扩展，不能视为已接入能力。",
    ]),
    ("04  数据契约、状态与证据模型", [
        "输入契约：单个 Add / ReLU / GELU；正整数形状，1–6 维，元素总数不超过 4,194,304；FP32；支持 atol 与 rtol，须为 0 到 0.1 的有限非负数。固定种子 20261126 用于复现随机流。Add 为两个等形状输入，ReLU / GELU 为单输入语义；工程中 ReLU 直调入口仍保留未参与计算的 y 缓冲以复用测试框架。",
        "任务状态包括 queued、running、awaiting_approval、completed、failed、cancelled。阶段状态包括 pending、running、done、failed。只有设计完成且人工批准后才进入实现。精度不通过时不进入候选性能比较；只有完整完成任务才出现在经验检索结果中。",
        "每个任务具有独立目录。task.json 保存目标、规格、审批、阶段、事件与产物索引。写入通过同目录临时文件替换实现原子快照；进程内使用锁保护状态更新，同任务只允许单执行线程。恢复跳过已完成阶段，未完成阶段重跑，因此文件生成采用确定命名和幂等覆盖。",
        "manifest.json 对导出文件逐项记录 SHA-256 与字节数，不把清单自身纳入哈希，避免自引用。校验和用于检测产物改动，不等同于可信签名。NPU 原始证据独立保存环境、编译命令、返回码、stdout / stderr、原始采样、正确性和对应源文件摘要。",
    ]),
    ("05  正确性验证与 CPU 候选搜索", [
        "CPU 候选使用 FP32 NumPy 运算，独立参考将输入转成 FP64 后计算。判据是逐元素 abs(actual-reference) ≤ atol + rtol × abs(reference)，并要求候选输出为有限数。测试数据覆盖零值、负零、正负随机数以及 1、7、8、15、16、31、32、33、127、255、256、257、1023、1024、1025 和任务规模，去重后执行。",
        "GELU 的定义为 0.5x × [1 + tanh(√(2/π) × (x + 0.044715x³))]。它是 tanh 近似，不能与 erf 精确定义混用。未实现 GELU NPU 内核，系统不会为 GELU 导出错误标记的 Add 内核。当前验证范围是固定种子、有限值和定义的输入分布，不声称穷尽 IEEE-754 极端输入。",
        "CPU 搜索比较 chunk=256、1024、8192 和整段向量化。每个候选先运行边界精度校验，再预热 3 次、采样 9 次，保留所有微秒数据，以中位数选择最优配置。时间来自 perf_counter_ns。NumPy 分块差异包括 Python 循环开销，CPU 收益不能推广到 NPU 或人工开发效率。",
        "经验复用限定同算子、同数据类型与 CPU 设备类别。历史最佳 chunk 可提前进入有限预算候选集；新任务仍重跑精度与性能。经验用于排序建议，不直接接受历史数值。失败任务不会写入成功经验，跨设备经验不会用作 NPU 性能证据。",
    ]),
    ("06  Ascend C 内核与上板验证", [
        "NPU 工程由 kernel.asc、main.asc、CMakeLists.txt 与 run_npu.py 构成。使用 CANN ASC CMake 包、dav-2201 目标架构，在真实 910B4 环境编译。ACL 主机程序按 --device 初始化当前环境的逻辑设备，通过 aclrtGetSocName 保存运行时身份，分配设备内存并传输输入，启动内核、等待同步、读回输出，检查每个 ACL 返回值。",
        "内核以 8 个 FP32 元素为 32B 对齐单位进行多核分配，空块不做计算。每个活跃块按 tile 切分，尾部用 DataCopyPad 及实际 count 处理；TQue / EnQue / DeQue 管理输入输出缓冲和依赖。Add 使用 AscendC::Add，ReLU 使用 AscendC::Relu。候选包含 1 或 2 份缓冲分配，但不声称单独证明双缓冲流水重叠的收益。",
        "四个候选为 (tile, cores, buffers)：(256,1,1)、(1024,8,1)、(2048,20,2)、(4096,20,2)。每个候选在 1,048,576 个 FP32 元素上执行，读回输出与 NumPy FP64 参考比较。每个规模使用 seed+elements 重置随机生成器，使所有候选使用完全相同的输入字节，并保存输入 SHA-256。最佳候选再运行 30 组边界回归后才能通过最终验收。",
        "计时使用 aclrtEventElapsedTime。5 次预热后，进行 9 组采样，每组在同一流中串行执行 20 次，设备事件耗时除以执行次数。结果为批次内的每次执行设备事件时长，不包含主机分配与 H2D / D2H，不是完整调用端到端延迟。当前未运行 msprof 指令分析或 mssanitizer，不提供这些工具的通过结论。",
    ]),
    ("07  实机结果与适用范围", [
        "采集环境为 AtomGit Notebook 的 Ascend 910B4，CANN 9.2.1，aarch64 Linux，Python 3.11.18，npu-smi 25.5.1。v2 在 2026-11-26 重新采集，旧版原始证据保留。原始 JSON 保存 UTC 时区时间，阅读材料转成北京时间。",
        f"Add 起始配置中位耗时 {ADD['baseline_us']:.3f} µs，最佳配置 {ADD['best_us']:.3f} µs，相对比值 {ADD['speedup']:.2f} 倍。ReLU 起始配置 {RELU['baseline_us']:.3f} µs，最佳配置 {RELU['best_us']:.3f} µs，比值 {RELU['speedup']:.2f} 倍。两者最佳均为 tile=4096、20 核、2 份缓冲分配，30 组边界回归全部通过。",
        "报告基线统一为本项目 tile=1024、8 核、单缓冲实现。tile=256、单核的慢速候选仅保留在原始数据中作为调优对照，不用于报告加速比。该实验不能证明优于官方算子库、竞赛最优解或其他框架，也不能把整体变化归因于单一分块或双缓冲策略。",
        "原始采样中可能出现运行抖动，采用中位数减少偶发影响，仍建议在独占硬件上做多批次重复。性能结论仅限本次形状、数据类型、候选实现和环境。发布包附有v2 上板源文件，其四项 SHA-256 与四份 v2 NPU 证据完全一致，可按脚本重建并复采。",
    ]),
    ("08  软件验证、部署与复现", [
        "原工作区共 103 项测试通过，其中 57 项属于新增产品与实际 SDK 集成测试，46 项为既有回归。新增测试覆盖不支持需求的拒绝、真实数值与故障检测、审批阻断、失败不入库、ZIP 哈希校验、任务隔离、取消状态保护、重启恢复、路径与请求来源校验、GELU 能力边界，以及实际 SDK 的节点顺序和错误传播。第三方 SDK 产生的弃用告警保留在测试记录中。",
        "Windows 免安装版无需 Python 或联网，解压后双击 KernelSwarm.exe 即可，使用 builtin 编排。源码版需要 Python 3.11–3.13，Windows 双击“启动演示.bat”，或执行 python tools/launch_demo.py。启动器创建隔离 .venv，首次安装 NumPy 后开启 127.0.0.1:8765。已有完整 SDK 时自动启用 openJiuwen；执行“安装并启动openJiuwen版.bat”可安装锁定的 SDK，首次需联网且安装时间取决于网络。Linux 使用 bash start_demo.sh。",
        "NPU 复现进入 01_DEMO/npu_project_v2，加载当前 CANN 安装的 set_env.sh，设置 ASCEND_HOME_PATH 后执行 python run_npu.py --operator Add --elements 1048576 --output Add-new.json。ReLU 改为 --operator ReLU。脚本向 --output 指定的新文件保存结果，失败也保留编译与执行日志。运行要求 Linux aarch64 / 910B / CANN 9.2.1 / NumPy / CMake，与普通 Windows 的本地演示条件不同。",
        "本地 HTTP 写操作校验 Host、Origin 与请求标头，下载限于本任务产物目录，不接受任意路径或用户提交 shell。原型默认不暴露公网；没有远程身份系统、生产级租户隔离或 GPU/NPU 资源调度服务。生产部署需单独设计这些能力。",
    ]),
    ("09  商业价值与验证计划", [
        "首批目标是已有昇腾算子开发任务的小团队。交付价值在于减少需求、代码、测试日志和调优报告之间的手工交接，把失败定位、验收条件与复现实验保存为团队资产。高校与比赛开发者可作为试用入口，ISV 与算子维护团队更适合验证私有部署需求。当前未取得客户、收入或人工节时对照实验，不把产品假设写成实际业绩。",
        "商业模式假设包括团队订阅、私有部署和工程支持。轻量本地验证降低首次体验门槛，NPU 工程与可审计证据体现工程深度。是否愿意付费、部署成本与支持成本仍需访谈和试点验证，当前不设置未经验证的定价或市场规模。",
        "建议试点招募 2 个种子团队，各选择 10 个真实开发任务，比较“人工串联工具”与“工作流辅助”两组完成时间、首次验收通过率、复现成功率与证据齐备率。记录任务复杂度、工程师经验与失败原因，避免把同一简单算子的重复测试当作独立生产任务。",
        "下一阶段优先补齐真实任务的远程执行连接器、完整精度数据上传、NPU CI 和 mssanitizer。再接入可配置 LLM 与受控工具调用，评估 WorkSwarm 角色调度。跨设备、多模型、自动知识入库与 PR 协作以真实用户任务为验收条件逐步推进。",
    ]),
    ("10  能力边界、答辩与资料来源", [
        "问：是否已经把初赛提到的 187 项 CANN Skill 全部接入？答：没有。本版实现 8 个可执行技能组件，覆盖当前三个算子的核心闭环。历史 Skill 清单是初赛知识资产，不能等同于复赛已集成能力。",
        "问：是否真的使用 openJiuwen？答：是。0.1.21 公开 Workflow API 实际执行两段图，附有运行回执和实际 SDK 测试。当前不声称已采用 WorkSwarm、Persistent Agent 或 A2A。问：是否全流程 NPU 在线？答：本地网页运行 CPU 任务，NPU 独立工程真实编译、验证和调优，证据页展示已采集记录；当前网页没有自动连接 Notebook 的执行接口。",
        "问：性能提升如何解释？答：只相对本项目明示的起始配置，使用同形状、同数据类型和同一硬件的 ACL 设备事件比较；没有与官方最优算子比较。问：多角色是否使用 LLM 自主推理？答：本版是领域规则和工具组件，支持扩展模型接口的架构演进，但不把确定性执行描述为模型自主推理。",
        "资料来源：初赛 KernelSwarm 创意大纲、创意说明和 WorkBuddy 历史记录；当前工作区 AscendForge 原型；openJiuwen 0.1.21 官方发行源码与 Apache-2.0 许可；CANN SDK 头文件与真实编译反馈；本项目自采 NPU / CPU 数据。赛事要求于2026-11-27复核：四项DEMO材料齐备。官网赛题详情写ZIP不超过500MB、5次提交，实际提交页写不超过5GB、10次，本包采用更严格的500MB限制。页头DEMO截止显示2027-01-31，最终以官网阶段和组委会通知为准。",
    ]),
]

GUIDE = """# 算子蜂群 KernelSwarm · 评审运行指南

队伍：天空属于哈夫卡。方向：Coding。版本：1.2，2026-11-27。

## 提交包内容

- 01_DEMO：可运行原型、源代码、启动器、57 项产品测试、可复现 NPU 工程。
- 02_演示视频：中文讲解视频，少于 3 分钟，另附字幕与脚本。
- 03_答辩PPT：可编辑 PPTX，备注区包含讲解提纲。
- 04_技术报告：PDF、Markdown、部署说明与能力清单。
- 05_实测证据：原始上板结果、对应源文件、SDK 调用回执、工作区回归记录。

## 先体验本地 DEMO

1. 解压 ZIP 后进入 01_DEMO。需要已安装 Python 3.11、3.12 或 3.13。
2. Windows 双击“启动演示.bat”；Linux 执行 `bash start_demo.sh`。
3. 首次自动创建隔离环境并安装 NumPy，需要联网。后续启动复用环境。
4. 浏览器打开 `http://127.0.0.1:8765`。终端保持运行，Ctrl+C 停止服务。
5. 创建 Add [8,1024] fp32，确认设计后查看阶段、精度、采样和下载。

## 体验实际 openJiuwen 编排

在 01_DEMO 执行 `python tools/launch_demo.py --sdk`，或双击“安装并启动openJiuwen版.bat”。
锁定 SDK 0.1.21，依赖安装可能需要几分钟。成功后页头显示实际 SDK 版本。
未安装 SDK 时可使用明确标注的 builtin 执行器；CPU 数值计算与门禁仍实际执行。
可查看 `workflow_receipts.json` 以及 05_实测证据中的实际 SDK 回执。

## 推荐的 3 分钟操作顺序

创建 Add 任务，确认设计，查看完成状态与 precision.json，下载工程。
勾选尾块错误注入，启动并确认第二次任务，观察验证失败、优化不执行。
切换 NPU 证据页，查看 Add / ReLU 原始样本和明确的基线配置。
切换技能与经验，观察成功任务经验；以 2 个候选预算运行同类任务，复用后重验。

## 在 910B / 910C 上复现

进入 npu_project_v2。已验证 910B4 / CANN 9.2.1 与 Ascend910_9362 / CANN 9.3.0，需要 Linux aarch64、Python、NumPy、CMake。
先加载实际安装目录的 set_env.sh，确认 ASCEND_HOME_PATH 与 bisheng 可用。

```bash
python run_npu.py --operator Add --elements 1048576 --output Add-new.json
python run_npu.py --operator ReLU --elements 1048576 --output ReLU-new.json
```

输出由 --output 指定。脚本拒绝覆盖已有文件；每次复采使用新文件名。
原始提交证据见 evidence/npu，保持只读；新的复采结果请使用新的文件名。
默认逻辑设备 0。910B Notebook 已验证设备 0；本次 A3 使用 --device 1。其他环境需重新核对映射与健康状态。

## 复现测试

```bash
python -m pip install -r requirements-dev-demo.txt
python -m pytest -q
```

独立产品包含 57 项测试；未安装 SDK 时实际 SDK 测试跳过。工作区完整回归为 103 项。
本地数据存于 workspace/kernelswarm。每个任务目录含任务状态、产物、原始样本和哈希清单。
若端口被占用，直接运行 `python -m kernelswarm --port 8767`，先设置 PYTHONPATH=src，
或执行 `python -m pip install -e .` 后运行。任务恢复以磁盘阶段状态为准。

## 能力范围

本地：Add、ReLU、GELU tanh 近似，等形状 FP32，最多 4,194,304 元素。
NPU：已验证 Add、ReLU FP32；不包含 GELU NPU 内核。
网页当前任务为 CPU 实测，NPU 页面是已采集结果，不是在线 Notebook 调度。
本版角色为领域工具组件，不依赖外部 LLM。WorkSwarm / A2A / 自动 PR 为后续规划。
NPU 加速比相对本项目 8 核 / tile=1024 / 单缓冲配置，不是相对官方库。
"""



CADD = json.loads((ROOT / "evidence/npu/Add_910C_v2.json").read_text("utf-8"))
CRELU = json.loads((ROOT / "evidence/npu/ReLU_910C_v2.json").read_text("utf-8"))
INDEX = json.loads((ROOT / "src/kernelswarm/data/repositories.json").read_text("utf-8"))
SECTIONS.extend([
    ("11  910C / A3 实测与跨设备边界", [
        "通过用户提供的 Edge CANNLab A3 环境实测，运行时 aclrtGetSocName 返回 Ascend910_9362，CANN 9.3.0，Linux aarch64。npu-smi 显示一个芯片 Alarm、另一芯片 OK；本次指定逻辑设备 1 执行，完整 npu-smi 输出随证据保存，不能将共享开发环境等同于独占、无干扰的硬件实验。",
        f"A3 Add：项目基线 {CADD['baseline_us']:.3f} µs，最佳 {CADD['best_us']:.3f} µs，项目内比值 {CADD['speedup']:.2f} 倍。ReLU：基线 {CRELU['baseline_us']:.3f} µs，最佳 {CRELU['best_us']:.3f} µs，比值 {CRELU['speedup']:.2f} 倍。两种算子均完成四个候选的精度与采样，以及最佳候选 30 个不同规模的边界回归。",
        "两边使用相同四个源文件、1,048,576 个 FP32 元素、相同候选和每个规模的固定输入字节，源文件 SHA-256 与输入摘要已核对。但 910B 使用 CANN 9.2.1，A3 使用 9.3.0，编译器也不同，因此产品的严格比较门禁拒绝直接生成芯片性能比值。当前表格仅用于说明在两种实机环境成功运行及各自的内部候选收益。",
        "NPU v2 工程新增 --device、--expect-soc、--output 参数。主机程序在执行前检查可选的精确 SoC 约束，runner 记录每个候选的设备身份和输入 SHA-256，防止设备名称手工填写或不同候选输入混用。原始 v1 证据与源码只读保留，旧版缺少固定输入凭证时要求重新采集 v2。"
    ]),
    ("12  CANN 仓库关联与可追溯检索", [
        f"接入 {len(INDEX['repositories'])} 个公开仓库，索引 {len(INDEX['entries']):,} 条相关代码和文档路径。GitCode：cann/ops-math、ops-nn、ops-transformer、asc-devkit；Gitee：ascend/ascendc-api-adv、samples；GitHub：Ascend/samples、pytorch。数据为 2026-11-26 采集的真实 Git commit 快照，索引保留 commit、路径、blob SHA、采集时间和原始树摘要。",
        "网页支持按算子或路径关键词检索、按平台过滤，并打开固定 commit 的来源链接。任务先验阶段用算子名检索前 12 条引用，导出 repository_references.json；它们作为人工核对依据，尚未被自动转换为算子实现。路径检索避免 Add 命中 addmm、ReLU 命中 GELU；相关融合或变体仍须核对数学语义。",
        "索引来自允许列表中的公开 Git 仓库，刷新脚本只读取 Git 树，不检出或执行第三方代码。离线体验使用打包快照，无网络时仍可检索。刷新失败保留旧快照并标注缓存状态。不同平台的同名仓库各自保留版本，不假定它们字节相同。旧 Gitee 高阶 API 仓库标注停止维护并降低排序，当前实现应优先核对现行维护仓库。",
        "证据页新增 JSON 导入和比较条件检查。导入检查编译返回码、边界回归、计时协议、九组原始样本、中位数、基线和最佳值、加速比及源码摘要格式。文件按内容 SHA-256 保存，重复导入幂等且不覆盖已有证据。该检查仅验证记录内部一致性，不能替代源码复现、签名或硬件可信认证。"
    ])
])
GUIDE += "\n## 仓库检索与证据导入\n\n打开 CANN 仓库检索，输入 Add / ReLU / GELU，按平台筛选。每个任务的 repository_references.json 固定引用版本。\n维护者可执行 python tools/refresh_repositories.py 刷新允许列表，需要 Git 和公网。\nNPU 页选择实测 JSON 导入。跨设备比较遇到 CANN、编译器、输入或源码差异会明确拒绝。\n910C 使用 --device 选择实际健康的逻辑设备，必要时用 --expect-soc Ascend910_9362 约束型号。\n"

SECTIONS.append(("13  v1.2 界面与可选策略接口", [
    "网页统一为黑白玻璃界面，使用原创蜂巢轨道标志、离线 Lucide 图标、宋体标题与黑体正文。背景为静态银灰光晕，面板采用独立裁切的半透明磨砂层，列表仅作轻微透明高亮。执行链路每阶段至少展示1秒，2px方形流光带渐隐拖尾；真实执行和计时不受展示队列影响。动效可关闭并尊重系统减少动态设置。答辩 PPT 基于官方中文模板编辑，保留封面、章节布局和品牌页脚，并更新为当前界面截图。",
    "默认网页工作流仍无需模型。新增可选 CLI 策略接口，使用 openJiuwen Model API 适配提供工具调用能力的模型服务。模型配置通过维护者进程环境变量读取，不向浏览器提供密钥，也不默认使用其他应用登录凭证。未配置时明确报错，不自动切换为伪造模型回复。",
    "实验工具提供仓库路径检索、候选表达式提交、独立参考校验、CPU 采样和结束门禁。候选仅支持有限数组表达式，使用白名单 AST 解释执行，不使用 eval、exec、任意 Python 或 shell。新候选使原验证及采样失效；只有同一候选摘要通过验证和计时后，finish 才能完成。",
    "已完成脚本夹具的错误表达式→失败反馈→修订表达式→重验→采样→结束测试；每次工具观察与结果持久化，预算耗尽或取消会停止。该记录明确标注 scripted_test_fixture，不是实际模型推理证据，不代表通用代码自动修复或 NPU 内核生成。SDK 适配层使用替身传输测试，尚未连接真实模型服务。"
]))
GUIDE += """
## 前端交互验收

四个页面统一采用宋体标题、黑体正文、Lucide 图标与原创蜂巢轨道标志。
面板玻璃效果裁切在边界内，鼠标悬停不会产生外扩光圈。
实时链路每阶段至少展示1秒，真实执行与测量时间不被延长或改写。
历史任务直接显示结果；取消立即停止展示；验证失败后不展示优化和交付。
如本机有 Node.js，可执行 `node --test tests/stage_timeline.test.cjs` 检查8项时序用例。
本项目工作区路径下使用 `node --test tests/kernelswarm/stage_timeline.test.cjs`。

## 可选模型策略接口

默认网页无需模型。配置方法见 config/model.env.example 与 Agent接口与闭环说明.md。
脚本闭环测试：python tools/run_agent_loop.py --fixture --output workspace/fixture-new.json
此命令运行显式测试夹具，不调用模型。配置环境变量并安装 SDK 后，去掉 --fixture 可运行模型策略。
实验支持 Add / ReLU / GELU FP32，最多 262144 元素，仅执行受限数组表达式的 CPU 校验。
"""

def style_pdf():
    pdfmetrics.registerFont(TTFont("YaHei", "C:/Windows/Fonts/simhei.ttf"))
    pdfmetrics.registerFont(TTFont("YaHeiBold", "C:/Windows/Fonts/simsun.ttc", subfontIndex=0))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("CNBody", fontName="YaHei", fontSize=10.3, leading=18.5,
                              spaceAfter=13, textColor=colors.HexColor("#24262c"), wordWrap="CJK"))
    styles.add(ParagraphStyle("CNHead", fontName="YaHeiBold", fontSize=21, leading=31,
                              spaceAfter=24, textColor=colors.black, wordWrap="CJK"))
    styles.add(ParagraphStyle("CNTitle", fontName="YaHeiBold", fontSize=34, leading=49,
                              spaceAfter=22, textColor=colors.black, wordWrap="CJK"))
    styles.add(ParagraphStyle("CNSub", fontName="YaHei", fontSize=13, leading=23,
                              spaceAfter=16, textColor=colors.HexColor("#62656d"), wordWrap="CJK"))
    styles.add(ParagraphStyle("CNTable", fontName="YaHei", fontSize=9.5, leading=15,
                              textColor=colors.black, wordWrap="CJK"))
    return styles


def footer(canvas, doc):
    canvas.setFont("YaHei", 8)
    canvas.setFillColor(colors.HexColor("#74767e"))
    canvas.drawString(48, 25, "KernelSwarm 算子蜂群 · 天空属于哈夫卡队 · DEMO 技术报告")
    canvas.drawRightString(547, 25, str(doc.page))


def table(rows, styles, widths):
    t = Table([[Paragraph(html.escape(str(c)), styles["CNTable"]) for c in row] for row in rows], colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff0f2")),
        ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#d9d9d9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


def main():
    styles = style_pdf()
    md = "# 算子蜂群 KernelSwarm 技术报告\n\n天空属于哈夫卡队 · 复赛 DEMO v1.2 · 2026-11-27\n\n"
    for title, paragraphs in SECTIONS:
        md += "## " + title + "\n\n" + "\n\n".join(paragraphs) + "\n\n"
    md += "## NPU 原始配置中位数\n\n|配置（tile/核/缓冲）|Add µs|ReLU µs|\n|---|---:|---:|\n"
    for a, r in zip(ADD["candidates"], RELU["candidates"]):
        md += f"|{a['tile']}/{a['cores']}/{a['buffers']}|{a['median_us']:.3f}|{r['median_us']:.3f}|\n"
    md += "\n## 公开来源\n\n赛事：https://developer.huaweicloud.com/competition/information/1300000328/circumstance\n\nopenJiuwen 官方源码：https://gitcode.com/openJiuwen/agent-core\n\nSDK 版本来源：https://pypi.org/project/openjiuwen/0.1.21/\n\nCANN 文档：https://www.hiascend.com/document\n"
    (OUT / "KernelSwarm_技术报告.md").write_text(md, "utf-8")
    (OUT / "运行与复现指南.md").write_text(GUIDE, "utf-8")
    screenshots = {1: ("v1_2_home.jpg", "图 1  本地工作台与设计确认"),
                   2: ("v1_2_workflow.jpg", "图 2  实际工作流执行与工程产物"),
                   4: ("v1_2_fault.jpg", "图 3  尾块错误触发精度门禁"),
                   8: ("v1_2_knowledge.jpg", "图 4  已实现技能与通过验证的经验")}
    story = [Spacer(1, 65), Paragraph("算子蜂群<br/>KernelSwarm", styles["CNTitle"]),
             Paragraph("昇腾算子工程的证据驱动工作流", styles["CNSub"]), Spacer(1, 32),
             Paragraph("技术报告与项目文档", styles["CNHead"]),
             Paragraph("天空属于哈夫卡队<br/>openJiuwen 智能体创新大赛 · Coding 方向<br/>复赛 DEMO v1.2<br/>2026 年 11 月 27 日", styles["CNSub"]), Spacer(1, 40),
             Paragraph("实际 openJiuwen 工作流 · 可运行 CPU 原型<br/>910B4 与 A3 真实编译及数值回归 · 原始采样可追溯", styles["CNBody"]), PageBreak()]
    for idx, (title, paragraphs) in enumerate(SECTIONS):
        story.append(Paragraph(title, styles["CNHead"]))
        for p in paragraphs:
            story.append(Paragraph(html.escape(p), styles["CNBody"]))
        if idx in screenshots:
            image_name, caption = screenshots[idx]
            src = SCREEN / image_name
            from PIL import Image as PillowImage
            iw, ih = PillowImage.open(src).size
            h = 255 * ih / iw
            story += [Spacer(1, 10), Image(str(src), width=255, height=h, hAlign="LEFT"),
                      Spacer(1, 7), Paragraph(caption, styles["CNTable"])]
        if idx == 6:
            rows = [["配置：tile / 核 / 缓冲", "Add 中位数 µs", "ReLU 中位数 µs"]]
            for a, r in zip(ADD["candidates"], RELU["candidates"]):
                rows.append([f"{a['tile']} / {a['cores']} / {a['buffers']}", f"{a['median_us']:.3f}", f"{r['median_us']:.3f}"])
            story += [Spacer(1, 7), table(rows, styles, [205, 145, 145])]
        if idx == 9:
            story += [Spacer(1, 10), Paragraph("公开参考入口", styles["CNSub"])]
            for s in ["https://developer.huaweicloud.com/competition/information/1300000328/circumstance", "https://gitcode.com/openJiuwen/agent-core", "https://pypi.org/project/openjiuwen/0.1.21/", "https://www.hiascend.com/document"]:
                story.append(Paragraph(html.escape(s), styles["CNTable"]))
                story.append(Spacer(1, 9))
        if idx < len(SECTIONS) - 1:
            story.append(PageBreak())
    doc = SimpleDocTemplate(str(OUT / "KernelSwarm_技术报告.pdf"), pagesize=(595.28, 841.89),
                            rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48,
                            title="KernelSwarm 算子蜂群 技术报告", author="天空属于哈夫卡队")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    manifest = {"project": "算子蜂群 KernelSwarm", "team": "天空属于哈夫卡", "date": "2026-11-27", "tests_workspace": 103, "tests_frontend_timeline": 8,
                "tests_new_product": 57, "npu": [{"operator": j["operator"], "baseline_us": j["baseline_us"], "best_us": j["best_us"],
                                                 "speedup": j["speedup"], "edge_cases": len(j["cases"])} for j in [ADD, RELU, CADD, CRELU]],
                "baseline": {"tile": 1024, "cores": 8, "buffers": 1}, "sdk": "openjiuwen==0.1.21"}
    (OUT / "交付信息.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), "utf-8")
    print("Generated report, guide and evidence summary")


if __name__ == "__main__":
    main()
