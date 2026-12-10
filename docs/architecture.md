# 系统架构设计

## 1. 设计目标

KernelSwarm 面向已有昇腾算子开发任务的小团队，目标是把“需求描述、设计确认、数值验证、候选实测、工程交付”串成一条可接续、可审计的工作流，减少需求、代码、测试日志和调优报告之间的手工交接。

本阶段的设计约束：

- 本地可独立运行，默认只监听 `127.0.0.1`，不需要公网服务。
- 核心链路必须真实执行数值计算与验证，不能使用预设结果或 Mock 数据。
- 精度不通过时不得进入性能比较，失败任务不得写入可复用经验。
- 任务状态、事件、产物必须落盘，进程重启后可以恢复。
- openJiuwen 组件必须出现在核心编排链路中，而不是只在架构图里出现。

## 2. 总体架构

### 2.1 架构图

![系统架构](architecture.svg)

### 2.2 分层说明

| 层 | 组成 | 职责 |
|---|---|---|
| 交互层 | 静态 Web 页面（HTML/CSS/JS） | 任务输入、阶段展示、人工确认、事件轨迹、产物下载、NPU 证据查看 |
| 服务层 | Python `ThreadingHTTPServer` | 提供任务 API、静态资源、下载与证据导入；校验 Host、Origin 与 `X-KernelSwarm` 请求头 |
| 编排层 | openJiuwen Workflow / WorkflowComponent / WorkflowCard / Start / End / create_workflow_session | 把确认前 3 个阶段和确认后 4 个阶段组织成两段图，负责节点连接与执行传播 |
| 领域层 | 规格解析、参考计算、精度门禁、候选基准、工程生成 | 真实 NumPy 计算、FP64 参考比较、候选采样、产物与清单生成 |
| 状态层 | TaskStore（JSON 原子快照 + 线程锁） | 任务状态、阶段状态、审批、事件、产物索引；跨进程恢复 |
| 证据层 | 任务产物目录、`manifest.json`、NPU 原始 JSON | 记录 SHA-256、原始采样、编译日志、环境与运行回执 |

交互层与编排层之间没有常驻消息队列。一次任务在独立线程中推进，HTTP 请求只负责创建任务、审批、取消、读取状态与下载产物。

## 3. 多 Agent 协作流程

### 3.1 Agent 分工

本版本的“Agent”是具有明确输入、输出和验证职责的领域工具组件，由规则与数值程序执行，不依赖外部大模型。七个命名角色对应七个可执行阶段：

| 阶段 | 角色 | 主要职责 | 主要输出 |
|---|---|---|---|
| spec | 规格 Agent | 校验算子、形状、数据类型、容差 | 规格与验收条件 |
| prior | 先验 Agent | 检索仓库引用与同算子历史经验 | `repository_references.json`、经验命中 |
| design | 设计 Agent | 给出分块、对齐、尾块约束与候选范围 | 设计说明、候选清单 |
| implement | 实现 Agent | 生成参考计算、CPU 候选与 Ascend C 工程 | 源码、工程目录 |
| verify | 验证 Agent | FP64 参考与 FP32 候选比较，执行边界用例 | `precision.json` |
| optimize | 性能 Agent | 对通过精度的候选预热、采样、比较 | `benchmark.json` |
| deliver | 交付 Agent | 生成清单、经验与可下载工程 | `manifest.json`、经验记录 |

确认前只执行 spec / prior / design；人工批准后才执行 implement / verify / optimize / deliver。拒绝审批则任务停止，不产生后续阶段。

### 3.2 协作机制

- 阶段由 openJiuwen Workflow 图连接，前一个节点的输出通过图传播到后一个节点。
- 每个 `RoleComponent.invoke` 实际调用对应的领域函数，SDK 负责节点顺序与执行传播。
- 两段图在应用层的人工审批处相接；审批与跨进程持久化由项目自己的 TaskStore 管理。
- 取消、失败、精度不通过都会停止后续阶段；已产生的证据保留。

## 4. 上下文与记忆

- 任务上下文保存在 `task.json`：目标、规格、审批、阶段、事件、产物索引。
- 写入采用同目录临时文件替换，避免半写状态；进程内使用锁保护状态更新。
- 恢复时跳过已完成阶段，未完成阶段重跑；文件生成使用确定命名与幂等覆盖。
- “经验”只来自完整完成并通过验证的任务，检索限定同算子、同数据类型、CPU 设备类别；历史最佳只作为候选排序建议，新任务仍重跑精度与性能。
- 不把本地 JSON 检查点声称为 SDK 的长期 Memory。

## 5. 多模态设计

当前版本以文本需求、结构化 JSON、数值数组和代码产物为主，没有接入图像、语音等多模态输入。前端只负责展示与交互，不承担数值计算。

## 6. 接口设计

| 接口 | 方法 | 用途 |
|---|---|---|
| `/api/health` | GET | 版本、编排引擎、SDK 状态 |
| `/api/tasks` | POST | 创建任务（目标、预算、故障注入） |
| `/api/tasks/{id}` | GET | 读取任务状态、阶段、事件、产物 |
| `/api/tasks/{id}/actions` | POST | 审批、拒绝、取消、恢复 |
| `/api/tasks/{id}/download` | GET | 下载任务工程与证据 ZIP |
| `/api/tasks/{id}/artifacts/{name}` | GET | 读取任务产物 |
| `/api/npu-evidence` | GET | 读取已采集 NPU 证据 |
| `/api/npu-evidence/import` | POST | 导入并校验 NPU 实测 JSON |
| `/api/repositories/search` | GET | 检索固定 commit 的仓库路径 |
| `/api/skills` | GET | 读取技能与经验 |

所有写操作校验 `X-KernelSwarm: 1` 与同源 Origin；下载只允许任务产物目录内的文件。

## 7. 项目结构

```text
KernelSwarm/
├── src/kernelswarm/          # 产品代码：core、server、evidence、repositories、agent_loop、oj_runtime
│   ├── web/                  # 前端静态资源与 Lucide 图标
│   └── data/                 # 仓库索引与内置数据
├── tools/                    # 启动、截图、打包、材料与视频构建脚本
├── tests/                    # 产品测试与前端时序测试
├── ecosystem/                # 精度门禁 Skill（可独立复用）
├── evidence/                 # NPU 原始证据与复现源文件（只读）
├── docs/                     # 架构、技术方案、部署说明、生态说明
└── config/                   # 可选模型配置示例
```

## 8. openJiuwen 框架的使用位置

| 使用位置 | 组件 | 作用 |
|---|---|---|
| `src/kernelswarm/oj_runtime.py` | `Workflow`、`WorkflowCard`、`WorkflowComponent`、`Start`、`End`、`create_workflow_session` | 构建并执行两段工作流图 |
| `src/kernelswarm/core.py` | 调用 `run_graph` | 在审批前执行 3 节点，在审批后执行 4 节点 |
| `evidence/validation/openjiuwen_integration.json` | 运行回执 | 记录实际 SDK 执行的任务结果 |
| `workflow_receipts.json` | 任务产物 | 保存每段图的 workflow_id、状态、节点与输出 |

未使用 WorkSwarm、A2A、Persistent Agent 或 SDK Memory。安装失败或未安装 SDK 时，工作流可以使用显式标注的 builtin 执行器，界面显示实际后端；SDK 运行报错会记录失败，不会静默伪装成成功。
