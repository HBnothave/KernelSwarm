# 生态使用与贡献说明

## 一、生态使用情况

### 1.1 使用的 openJiuwen 框架能力

本作品实际使用 openJiuwen 0.1.21 的公开 Workflow 能力，而不是只在文档中提及：

| 能力 | 使用位置 | 作用 |
|---|---|---|
| `Workflow` | `src/kernelswarm/oj_runtime.py` | 为每个任务构建两段工作流图 |
| `WorkflowCard` | 同上 | 为图设置任务级 id 与名称 |
| `WorkflowComponent` | 同上 | 七个角色组件的基类，`invoke` 中执行领域函数 |
| `Start` / `End` | 同上 | 定义图的入口与出口 |
| `create_workflow_session` | 同上 | 创建执行会话 |

版本锁定在 `requirements-sdk.txt`，安装方式见 `docs/deployment.md` 与仓库 README。

### 1.2 接入方式及调用链路

调用链路：

```text
浏览器
  → 本地 HTTP 服务（/api/tasks）
  → TaskStore 创建任务
  → core.run()
      → openjiuwen Workflow（审批前 3 节点）
      → 人工确认（TaskStore 持久化）
      → openjiuwen Workflow（审批后 4 节点）
  → 任务产物 + workflow_receipts.json
```

关键代码：

```python
from openjiuwen.core.workflow import (
    Workflow, WorkflowCard, WorkflowComponent, Start, End, create_workflow_session
)

workflow = Workflow(card=WorkflowCard(id=task_id + "-" + stage_ids[0], name=...))
workflow.set_start_comp("start", Start())
for stage in stage_ids:
    workflow.add_workflow_comp(stage, RoleComponent(stage))
    workflow.add_connection(previous, stage)
    previous = stage
workflow.set_end_comp("end", End(), inputs_schema={"stage": "${" + previous + ".stage}"})
workflow.add_connection(previous, "end")
result = await workflow.invoke({"task_id": task_id}, create_workflow_session())
```

每个 `RoleComponent.invoke` 实际调用规格、先验、设计、实现、验证、优化、交付对应的领域函数。SDK 负责节点连接和执行传播；人工审批与跨进程持久化由项目自己的 TaskStore 负责。

运行回执：

- 任务目录中的 `workflow_receipts.json`：保存每段图的 `workflow_id`、状态、节点与输出。
- `evidence/validation/openjiuwen_integration.json`：实际 SDK 集成测试的运行结果。

### 1.3 使用生态能力前后的效果或效率变化

本版本没有做“人工串联工具”与“工作流辅助”的对照实验，因此不提供效率提升百分比。

可以确认的变化是：

- 七个阶段由同一张图串联，阶段顺序、输出传播和失败停止由框架统一管理。
- 每个任务自动留下审批记录、事件、精度与基准结果，减少需求、代码、测试日志之间的手工交接。
- 回执与产物可随任务下载，便于复现和评审。

这些是工程可追溯性的改善，不等同于已量化的人效提升。

- 30 分钟连续运行 31 轮任务（创建、审批、完成），0 失败，总耗时 1800 秒；日志随仓库保存。

## 二、生态贡献情况

### 2.1 贡献的生态资产

**Ascend Operator Gate（Skill）**

- 功能：在性能比较前，用 FP64 参考和边界用例验证 NumPy 算子候选是否满足 FP32 精度门禁。
- 适用场景：Add / ReLU / GELU 等逐元素算子的开发自检；可接入任意本地工作流。
- 输入：规格 JSON（算子、形状、dtype、atol、rtol、seed）与候选 Python 文件（`run(inputs)`）。
- 输出：机器可读 JSON（通过/失败、逐用例误差、首个失败位置、候选源码 SHA-256、环境）。
- 复用价值：与具体项目解耦，不依赖 openJiuwen SDK 或昇腾硬件；任何 NumPy 候选都可使用。
- 源码位置：https://github.com/HBnothave/KernelSwarm/tree/main/ecosystem/ascend-op-gate
- 测试：4 项 pytest 通过（正确候选通过、尾块错误失败、GELU tanh 近似、拒绝不支持算子）。
- 发布状态：已具备可运行源码、说明、示例与测试；Agentic Hub 发布链接在完成后补充。

### 2.2 issue / PR

| 类型 | 仓库 | 内容 | 链接 | 状态 |
|---|---|---|---|---|
| feature issue | openJiuwen agent-core | 工作流节点级回执、耗时与状态元数据 | https://github.com/openJiuwen-ai/agent-core/issues/3237 | 已提交 |
| bug-fix PR | openJiuwen agent-core | 复现、修复与回归测试 | 提交后补充 | 进行中 |


说明：feature issue 已提交；bug-fix PR 在评审期继续推进。未完成的条目不会写成“已合并”。

### 2.3 使用说明与调用示例

```bash
cd ecosystem/ascend-op-gate
python op_gate.py \
  --spec examples/add_spec.json \
  --candidate examples/candidate_add.py \
  --out report.json
```

示例输出（节选）：

```json
{
  "pass": true,
  "operator": "add",
  "max_abs_error": 2.38e-07,
  "max_rel_error": 5.96e-08,
  "cases": 16,
  "failed_cases": []
}
```

## 三、边界与合规

- 该 Skill 只做数值正确性验证，不做性能测量，不替代 NPU 实机验证。
- 不穷尽 IEEE-754 极端输入（NaN、Inf、次正规数）。
- 候选文件在本机执行，调用方应只运行可信代码。
- 资产为团队原创，未复制第三方实现；依赖 NumPy（BSD-3-Clause）。
