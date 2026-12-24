---
name: ascend-c-source-review-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  针对 Ascend C kernel 与 host tiling 源码做四角色并行工程评审：队列与同步生命周期、内存搬运与对齐、host tiling 与多核参数传递、发布前门禁汇总。评审意见必须引用具体代码位置。
  Use when 需要对昇腾算子开发中「Ascend C 源码工程评审蜂群」环节做多专家交叉审查、避免单一视角遗漏时。
  Do NOT use for 直接宣称 NPU 实测结果或绕过人工代码确认自动上板修改生产环境。
kind: swarm-skill
roles:
  - id: queue-sync-reviewer
    kind: ai_agent
    purpose: 审查 TPipe/TQue 声明深度、AllocTensor/EnQue/DeQue/FreeTensor 配对与同步原语使用
    skills: []
    tools: []
  - id: memory-align-reviewer
    kind: ai_agent
    purpose: 审查 GM/UB 指针步长、DataCopyPad 参数、尾块 mask 与可能的越界读写
    skills: []
    tools: []
  - id: host-tiling-reviewer
    kind: ai_agent
    purpose: 审查 host 侧 tile 计算、多核切分字段与 kernel 侧 TilingData 字段一致性
    skills: []
    tools: []
  - id: source-review-lead
    kind: ai_agent
    purpose: 合并评审意见、去重并分级 blocker/major/minor，给出 accept/reject
    skills: []
    tools: []
---

# Ascend C 源码工程评审蜂群 (ascend-c-source-review-swarm)

针对 Ascend C kernel 与 host tiling 源码做四角色并行工程评审：队列与同步生命周期、内存搬运与对齐、host tiling 与多核参数传递、发布前门禁汇总。评审意见必须引用具体代码位置。

## Roles

| id | 名称 | 职责 | 输出文件 |
|---|---|---|---|
| `queue-sync-reviewer` | 队列同步评审员 | 审查 TPipe/TQue 声明深度、AllocTensor/EnQue/DeQue/FreeTensor 配对与同步原语使用 | `queue_review.json` |
| `memory-align-reviewer` | 搬运对齐评审员 | 审查 GM/UB 指针步长、DataCopyPad 参数、尾块 mask 与可能的越界读写 | `memory_review.json` |
| `host-tiling-reviewer` | Host Tiling 评审员 | 审查 host 侧 tile 计算、多核切分字段与 kernel 侧 TilingData 字段一致性 | `tiling_review.json` |
| `source-review-lead` | 源码评审门禁长 | 合并评审意见、去重并分级 blocker/major/minor，给出 accept/reject | `source_verdict.json` |

## Workflow

1. **queue-sync-reviewer**：审查 TPipe/TQue 声明深度、AllocTensor/EnQue/DeQue/FreeTensor 配对与同步原语使用，写出 `queue_review.json`
2. **memory-align-reviewer**：审查 GM/UB 指针步长、DataCopyPad 参数、尾块 mask 与可能的越界读写，写出 `memory_review.json`
3. **host-tiling-reviewer**：审查 host 侧 tile 计算、多核切分字段与 kernel 侧 TilingData 字段一致性，写出 `tiling_review.json`
4. **source-review-lead**：合并评审意见、去重并分级 blocker/major/minor，给出 accept/reject，写出 `source_verdict.json`

## 输入与输出

- **输入**：用户提供的算子上下文材料（需求描述、候选参数、源码片段、测试/精度/基准 JSON 证据或交付摘要），建议落盘为 UTF-8 文件后传入路径。
- **输出**：各角色独立的 JSON 报告（见上表）以及最后一份门禁结论 JSON；结论中必须区分「已由证据证实的发现」「基于经验的风险推测」「仍需真实环境验证的事项」。

## 运行与依赖

依赖 openJiuwen Swarm / 支持 `kind: swarm-skill` 的蜂群运行时（内置 `readFile` / `writeFile` 文件读写工具，无需外部 API Key 或第三方连接器）。

## 使用场景示例

提交一段使用 `TQue<QuePosition::VECIN, 2>`、`DataCopy` 非对齐搬运且 host 侧按 20 核切分但 kernel 未读取 block_idx 偏移的示例代码，要求三方各自独立评审并汇总成带行号引用的修改清单。

本包为 SwarmSkill 编排技能（`kind: swarm-skill`），在支持 `swarm-skill` 的 Agent 宿主中加载后由 4 个角色按 `workflow.md` 协同执行；包结构与角色定义已通过本地 lint 实测（见下节结果）。
