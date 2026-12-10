# 算子蜂群 KernelSwarm

面向昇腾算子开发的可接续、可审计工作流 DEMO。输入算子需求，完成规格、先验、设计、人工确认、实现、精度验证、候选基准和工程交付。

**在线体验：<https://kernelswarm.gediao.icu/>** （公开 DEMO 实例，可直接创建任务；也可按下方步骤本地运行）

- 支持 Add / ReLU / GELU 三种等形状 FP32 算子，GELU 使用 tanh 近似。
- 网页任务使用 NumPy 真实计算；精度不通过不进入性能比较。
- 独立 Ascend C 工程在 910B4 与 A3 实机运行，原始记录与源文件留档。
- openJiuwen 0.1.21 Workflow 组件在实际编排链路中执行。

## 快速开始

需要 Python 3.11–3.13。

```bash
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools\launch_demo.py
# Linux
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/launch_demo.py
```

浏览器打开 `http://127.0.0.1:8765`。默认仅监听本机。

需要实际 openJiuwen 编排：

```bash
python tools/launch_demo.py --sdk
```

首次安装 0.1.21 需要联网；成功后页头显示实际 SDK 版本。

## 核心流程

1. 输入 `实现一个 Add 算子，输入 [8,1024] fp32`，选择搜索预算。
2. 规格、先验、设计完成后点击“确认并执行”。
3. 查看阶段、协作轨迹、指标与工程产物。
4. 下载工程与证据 ZIP；打开 `precision.json`、`benchmark.json`。
5. 勾选“注入尾块错误”再运行，可观察验证失败、优化与交付不执行。

## openJiuwen 使用

`src/kernelswarm/oj_runtime.py` 使用：

```python
from openjiuwen.core.workflow import (
    Workflow, WorkflowCard, WorkflowComponent, Start, End, create_workflow_session
)
```

确认前执行 `spec → prior → design`，确认后执行 `implement → verify → optimize → deliver`。每段图的实际回执保存在任务目录的 `workflow_receipts.json`。

未使用 WorkSwarm、A2A 或 SDK Memory；未安装 SDK 时回退到显式标注的 builtin 执行器。

## 生态资产

`ecosystem/ascend-op-gate/` 是一个独立的精度门禁 Skill：给定规格 JSON 与候选 Python，使用 FP64 参考和边界用例输出通过/失败报告。含示例与 4 项测试：

```bash
cd ecosystem/ascend-op-gate
python -m pytest tests -q
python op_gate.py --spec examples/add_spec.json --candidate examples/candidate_add.py
```

## NPU 证据

`evidence/npu/*_v2.json` 为 910B4 / CANN 9.2.1 与 A3 / CANN 9.3.0 的 Add / ReLU 实测记录；`evidence/npu_source_v2/` 为对应源文件，SHA-256 与记录一致。网页任务是本地 CPU 执行，不自动调度远程 NPU。

## 测试

```bash
python -m pytest -q
node --test tests/kernelswarm/stage_timeline.test.cjs
```

仓库内 62 项 Python 测试、8 项前端时序测试、4 项 Skill 测试，共 74 项全部通过。

## 目录

```text
src/kernelswarm/     产品代码与前端
tools/               启动、截图、材料与视频构建
tests/               产品测试与前端时序测试
evidence/            NPU 原始证据与源文件
ecosystem/           精度门禁 Skill
docs/                架构、技术方案、部署说明
config/              可选模型配置示例
```

## 限制

- 网页任务为本地 CPU 执行，不自动连接远程 NPU。
- 默认不使用大模型；可选模型工具闭环只有接口与脚本测试夹具。
- 未实现 GELU NPU 内核。
- 跨设备比较受 CANN 版本、编译器条件限制，产品门禁会拒绝不一致条件。
- 在线体验为单实例公开 DEMO（`https://kernelswarm.gediao.icu/`），无鉴权与多租户隔离；本地运行能力完整保留。

## 许可

Apache-2.0。第三方组件与许可见 `THIRD_PARTY_NOTICES.md`。
