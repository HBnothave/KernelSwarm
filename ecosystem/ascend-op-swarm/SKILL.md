---
name: ascend-op-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  昇腾算子开发蜂群：把一条算子需求经 规格→先验→设计→实现→精度门禁→性能比较→交付 七个角色，产出可审计的工程、精度报告与基准证据。
  Use when 需要为 Add / ReLU / GELU 等逐元素算子完成从需求到可验证实现与调优结论的端到端流程。
  Do NOT use for 矩阵乘、广播、融合算子，或需要自动调度远程 NPU 的场景。
kind: swarm-skill
roles:
  - id: spec
    kind: ai_agent
    purpose: 将自然语言需求固化为可执行的算子规格与验收条件
    skills: []
    tools: []
  - id: prior
    kind: ai_agent
    purpose: 在固定 commit 的 CANN 仓库索引中检索同算子参考路径并留档
    skills: []
    tools: []
  - id: design
    kind: ai_agent
    purpose: 给出分块、对齐、尾块策略与候选范围，交人工确认
    skills: []
    tools: []
  - id: implement
    kind: ai_agent
    purpose: 生成 FP64 参考、候选实现与 Ascend C 工程骨架
    skills: []
    tools: []
  - id: verify
    kind: ai_agent
    purpose: 用 FP64 参考与边界用例执行 FP32 精度门禁
    skills: []
    tools: []
  - id: optimize
    kind: ai_agent
    purpose: 仅对通过精度的候选做预热采样与中位数比较
    skills: []
    tools: []
  - id: deliver
    kind: ai_agent
    purpose: 生成逐文件哈希清单与可复用经验，完成交付
    skills: []
    tools: []
---

# 昇腾算子开发蜂群 (ascend-op-swarm)

七角色流水线蜂群：从一条算子需求出发，先立规格、再查先验、出设计并等人工确认，然后才生成实现；精度门禁不通过就停下，通过后才比较性能，最后交付带哈希的产物清单。

核心取舍是**先判断能否采纳，再比较速度**：参考结果一律用 FP64 计算，候选须满足混合容差，精度不过不进入性能比较、也不写入可复用经验。

## Workflow

0. **预检** — 读取 [dependencies.yaml](dependencies.yaml) 并确认依赖状态。
1. **spec 规格校验** — 把需求固化为 `spec.json`，拒绝广播、融合、矩阵乘等不支持形式。
2. **prior 先验检索** — 在固定 commit 的 CANN 仓库索引里检索同算子路径并留档，不执行外部代码。
3. **design 设计确认** — 给出分块、对齐、尾块策略与候选范围，**等待人工审批**。
4. **implement 实现生成** — 生成 FP64 参考、候选实现与 Ascend C 工程骨架。
5. **verify 精度门禁** — 边界用例 + 混合容差，失败即停。
6. **optimize 候选比较** — 只对通过精度的候选预热与采样，保留全部微秒数据。
7. **deliver 交付** — 逐文件 SHA-256 清单与经验沉淀。

## Roles

| id | Purpose | When dispatched | Role file |
|---|---|---|---|
| spec | 规格校验与验收条件 | 每次运行第 1 步 | [roles/spec.md](roles/spec.md) |
| prior | 固定 commit 仓库先验检索 | 每次运行第 2 步 | [roles/prior.md](roles/prior.md) |
| design | 分块/对齐/尾块设计，交人工确认 | 每次运行第 3 步 | [roles/design.md](roles/design.md) |
| implement | 参考、候选与工程骨架 | 人工确认后第 4 步 | [roles/implement.md](roles/implement.md) |
| verify | FP64 参考与边界用例门禁 | 每次运行第 5 步 | [roles/verify.md](roles/verify.md) |
| optimize | 精度通过后的候选基准 | 精度通过后第 6 步 | [roles/optimize.md](roles/optimize.md) |
| deliver | 哈希清单与经验交付 | 每次运行第 7 步 | [roles/deliver.md](roles/deliver.md) |

在分派每个队友之前，读取对应的角色文件并提取 `## Inline Persona for Teammate` 部分，直接粘贴到分派提示词中。

## Files

| File | What it contains | When to read |
|---|---|---|
| [workflow.md](workflow.md) | Mermaid 流程图、步骤协议、验收标准 | 首次分派前 — 完整执行手册 |
| [bind.md](bind.md) | 资源限制、行为约束、失败处理和降级模式 | 遇到限制、处理失败或需要降级时 |
| [roles/*.md](roles/) | 各角色身份、成功标准、边界、输出格式与 Inline Persona | 分派每个队友前 |
| [dependencies.yaml](dependencies.yaml) | 外部技能和工具依赖 | 启动时 |
| [examples/add-request.md](examples/add-request.md) | 一条 Add 算子的示例请求 | 首次试用时 |
