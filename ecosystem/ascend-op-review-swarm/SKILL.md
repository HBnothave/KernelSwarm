---
name: ascend-op-review-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  算子交付物三方评审蜂群：正确性评审、性能评审与发布门禁并行出具意见，汇总成 accept / reject 结论。
  Use when 收到一份算子实现与它的精度、基准证据，需要在发布前确认证据链是否成立时。
  Do NOT use for 从零开发算子（请用 ascend-op-swarm），也不替代真实上板复现。
kind: swarm-skill
roles:
  - id: precision-reviewer
    kind: ai_agent
    purpose: 审核精度证据：用例覆盖、容差公式、失败位置与边界规模
    skills: []
    tools: []
  - id: perf-reviewer
    kind: ai_agent
    purpose: 审核性能证据：是否只比较通过精度的候选、样本完整性与基线声明
    skills: []
    tools: []
  - id: release-gate
    kind: ai_agent
    purpose: 汇总三份意见并给出 accept/reject 结论与缺失证据清单
    skills: []
    tools: []
---

# 算子交付评审蜂群 (ascend-op-review-swarm)

对一份算子交付做三视角评审：正确性、性能、发布门禁。默认怀疑，直到证据自洽。

## Workflow

1. **precision-reviewer** 审 `precision.json`：用例是否覆盖边界规模、容差公式、是否全部有限
2. **perf-reviewer** 审 `benchmark.json`：是否只对通过精度的候选计时、是否保留全部样本、基线声明
3. **release-gate** 汇总：两条意见都通过才 accept，否则 reject 并列出缺失证据

## Roles

| id | Purpose | Role file |
|---|---|---|
| precision-reviewer | 精度证据评审 | [roles/precision-reviewer.md](roles/precision-reviewer.md) |
| perf-reviewer | 性能证据评审 | [roles/perf-reviewer.md](roles/perf-reviewer.md) |
| release-gate | 汇总与门禁 | [roles/release-gate.md](roles/release-gate.md) |

## Files

| File | What it contains | When to read |
|---|---|---|
| [workflow.md](workflow.md) | Mermaid 流程图、步骤协议、验收标准 | 首次分派前 |
| [bind.md](bind.md) | 资源限制、行为约束、失败处理 | 遇到限制或异常时 |
| [roles/*.md](roles/) | 各角色身份、标准、边界与 Inline Persona | 分派每个队友前 |
| [dependencies.yaml](dependencies.yaml) | 外部依赖声明 | 启动时 |

## 使用示例

1. 输入材料：把待评审产物整理为一个目录，包含 `precision.json`、`benchmark.json`（可选 `manifest.json`）。
2. 在支持 Swarm Skill 的宿主中加载本目录（`kind: swarm-skill`），发出指令：
   > 请用 ascend-op-review-swarm 评审当前目录下的 precision.json 与 benchmark.json，输出 accept / reject 与缺失证据清单。
3. 输出结果（结构化 JSON，由 release-gate 汇总）：

```json
{"decision": "accept", "precision_passed": true, "perf_passed": true, "missing_evidence": [], "reviewed_files": ["precision.json", "benchmark.json"]}
```

若 `benchmark.json` 对精度未通过的候选计时，评审结论为 `reject` 并在 `missing_evidence` 中列出具体问题。
