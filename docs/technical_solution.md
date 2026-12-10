# 核心技术方案

## 1. 方案概述

KernelSwarm 把昇腾算子开发中重复出现的“需求理解、设计确认、数值验证、候选实测、工程交付”组织成一个可接续的本地工作流。用户输入一条算子需求（例如“实现一个 Add 算子，输入 [8,1024] fp32”），系统完成规格校验、先验检索和设计，等待人工确认后继续实现、验证、调优和交付。

本版本支持 Add、ReLU、GELU 三种等形状 FP32 算子，GELU 使用 tanh 近似。所有 CPU 结果来自真实 NumPy 计算；NPU 结果来自独立 Ascend C 工程的实机运行记录，二者在界面和文档中分开标注。

## 2. 核心模块与关键技术实现

| 模块 | 实现 | 关键点 |
|---|---|---|
| 规格解析 | `src/kernelswarm/core.py::parse_spec` | 单算子、1–6 维正整数形状、元素数 ≤ 4,194,304、FP32、atol/rtol 范围校验；拒绝广播、融合、矩阵乘等不支持形式 |
| 参考计算 | `core.py::reference` | 输入转 FP64 后计算，避免用 FP32 结果自证 |
| 精度门禁 | `core.py::validate` | 逐元素 `abs(actual-reference) ≤ atol + rtol × abs(reference)`，并要求输出有限 |
| CPU 候选 | chunk=256 / 1024 / 8192 / 整段 | 先过精度，再预热 3 次、采样 9 次，保留全部微秒数据，以中位数选择 |
| 任务状态 | `TaskStore` | JSON 原子快照、线程锁、单执行线程、任务目录隔离 |
| 工程生成 | `write_manifest` / 产物导出 | 逐文件 SHA-256 与字节数；清单不含自身哈希 |
| NPU 工程 | `evidence/npu_source_v2` | Ascend C 直调；ACL 设备事件计时；30 组边界回归 |
| 证据导入 | `evidence.py` | 校验编译返回码、边界回归、原始采样、中位数、源码摘要；拒绝条件不一致的比较 |
| 仓库检索 | `repositories.py` | 8 个公开仓库、24,734 条固定 commit 路径；保留 commit、blob SHA、采集时间 |
| 前端 | `src/kernelswarm/web` | 黑白玻璃界面、宋体标题/黑体正文、离线 Lucide 图标；执行链路每阶段至少展示 1 秒 |

## 3. Agent 任务执行及协作机制

### 3.1 执行流程

1. 创建任务：解析需求，写入 `queued`。
2. 审批前图：openJiuwen Workflow 依次执行 `spec → prior → design`。
3. 人工确认：任务进入 `awaiting_approval`；拒绝则停止。
4. 审批后图：`implement → verify → optimize → deliver`。
5. 交付：生成工程 ZIP、`manifest.json`、精度与基准结果、经验记录。

阶段状态为 `pending / running / done / failed`；任务状态为 `queued / running / awaiting_approval / completed / failed / cancelled`。

### 3.2 协作机制

- 每个角色是 `WorkflowComponent` 的子类，`invoke` 中实际调用领域函数；SDK 负责节点连接与执行传播。
- 两段图在应用层的人工审批处相接，审批与持久化由 TaskStore 负责。
- 精度不通过时，`verify` 失败，`optimize` 与 `deliver` 不执行，不写入成功经验。
- 取消立即停止后续阶段，已产生证据保留。
- 重启后从最近完成阶段恢复，未完成阶段重跑。

## 4. 多模态交互实现

当前版本以文本需求、结构化 JSON、数值数组和代码产物为主，没有接入图像、语音等多模态输入或输出。前端只负责交互与展示。

## 5. 个性化与会话管理

- 每个任务独立目录；`task.json` 保存目标、规格、审批、阶段、事件和产物索引。
- 任务历史可切换；历史任务直接显示已有结果，不重放加载动画。
- 执行链路每阶段至少展示 1 秒，但展示队列不修改真实执行时间、`duration_ms` 或实测数据。
- 经验检索限定同算子、同数据类型、CPU 设备类别；历史最佳仅用于候选排序，新任务仍重跑验证。

## 6. openJiuwen 框架及生态能力使用说明

实际使用 openJiuwen 0.1.21 的公开 API：

```python
from openjiuwen.core.workflow import (
    Workflow, WorkflowCard, WorkflowComponent, Start, End, create_workflow_session
)
```

- `Workflow` + `WorkflowCard`：为每个任务构建两段命名工作流。
- `WorkflowComponent`：七个角色组件，`invoke` 中执行对应领域函数。
- `Start` / `End`：定义图的入口与出口。
- `create_workflow_session`：创建执行会话。
- 回执：`workflow_receipts.json` 保存 `workflow_id`、状态、节点与输出；`evidence/validation/openjiuwen_integration.json` 是实际 SDK 运行记录。

默认网页在安装 SDK 时使用 openJiuwen 编排；未安装时回退到显式标注的 builtin 执行器，界面显示实际后端。未使用 WorkSwarm、A2A、Persistent Agent 或 SDK Memory，不把这些列为已接入能力。

## 7. 关键创新点与技术特色

1. **审批门禁嵌入工作流**：确认前只做规格、先验、设计；确认后才执行实现与验证，避免未经确认的代码生成。
2. **精度优先于性能**：FP64 参考 + 混合容差；精度不通过不进入候选比较，避免“快但错”的结果。
3. **可审计交付**：每个任务独立目录，产物逐文件 SHA-256；原始采样、事件、审批记录完整保留。
4. **真实 NPU 证据链**：v2 工程记录设备身份、输入 SHA-256、编译返回码、30 组边界回归；跨 CANN 版本比较会被门禁拒绝。
5. **展示与真实执行分离**：前端每阶段至少 1 秒的展示仅影响呈现，不修改后端计时与实测数据。
6. **本地优先**：默认 `127.0.0.1`，无外部模型依赖；写操作校验同源与请求头，下载限制在任务产物目录。

## 8. 执行可靠性

- 状态写入使用同目录临时文件替换，避免半写。
- 单任务单执行线程，进程内锁保护状态更新。
- 任务恢复跳过已完成阶段，文件生成幂等覆盖。
- 取消、失败、精度不通过均保留诊断，不伪装成功。
- NPU 证据导入校验内部一致性；不把“记录一致”说成“硬件可信认证”。
- 仓库内 62 项 Python 测试（`pytest`）、8 项前端时序测试（`node --test`）、4 项 Skill 测试，共 74 项全部通过。
- 30 分钟长稳循环：31 轮任务全部完成，0 失败，总耗时 1800 秒（2026-12-03）。

## 9. 当前实现范围、已知限制及后续规划

### 9.1 当前实现范围

- 本地 Web DEMO：Add / ReLU / GELU，FP32，等形状输入。
- CPU 真实数值验证与候选基准；审批、取消、恢复、历史、下载。
- openJiuwen Workflow 两段图与运行回执。
- 独立 Ascend C Add / ReLU 工程，910B4 与 A3 实机记录。
- NPU 证据页、仓库检索页、技能与经验页。
- Windows 免安装版与源码启动器。

### 9.2 已知限制

- 网页任务为本地 CPU 执行，不自动调度远程 NPU。
- 默认不使用大模型；可选模型工具闭环只有接口与脚本测试夹具，未配置真实模型服务。
- 未实现 GELU NPU 内核；不会把 Add 内核标记为 GELU。
- NPU 跨设备比较受 CANN 版本、编译器等条件限制，产品门禁会拒绝不一致条件。
- 在线体验为单实例公开 DEMO（`https://kernelswarm.gediao.icu/`），无鉴权与多租户隔离；本地运行能力完整保留。
- 没有生产级多租户、身份系统或资源调度。

### 9.3 后续规划

- 远程执行连接器、完整精度数据上传、NPU CI、mssanitizer。
- 可配置 LLM 与受控工具调用；评估 jiuwenswarm 的角色调度能力。
- 精度门禁 Skill 已完成封装与自测，下一步发布到 openJiuwen Agentic Hub 并补充更多资产类型（Plugin / SwarmSkill）。
- 以真实用户任务验证跨设备、多模型、自动知识入库与 PR 协作。
