# 协作流程：Ascend C 源码工程评审蜂群

## Overview

Leader 接收任务材料并分派给各专家角色；各专家独立产出 JSON 报告，最后由门禁角色（`source-review-lead`）综合所有报告给出最终裁决。

```mermaid
graph TD
    L[Leader 接收并整理输入材料] --> R1
    L --> R2
    L --> R3
    R1["queue-sync-reviewer"] --> G
    R2["memory-align-reviewer"] --> G
    R3["host-tiling-reviewer"] --> G
    R4["source-review-lead"] --> G
    G["source-review-lead 输出最终门禁结论"] --> Z[向用户汇报结论与遗留问题]
```

## Detailed Steps

### 步骤 1: 队列同步评审员（queue-sync-reviewer）
- **执行者**: queue-sync-reviewer
- **输入**: 原始材料
- **输出**: `queue_review.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 2: 搬运对齐评审员（memory-align-reviewer）
- **执行者**: memory-align-reviewer
- **输入**: 原始材料、前序公开参数约束
- **输出**: `memory_review.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 3: Host Tiling 评审员（host-tiling-reviewer）
- **执行者**: host-tiling-reviewer
- **输入**: 原始材料、前序公开参数约束
- **输出**: `tiling_review.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 4: 源码评审门禁长（source-review-lead）
- **执行者**: source-review-lead
- **输入**: 原始材料、前序公开参数约束
- **输出**: `source_verdict.json`
- **方式**: 串行汇总
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions

## Acceptance Criteria

1. 每个角色对应的输出文件均存在、JSON 可解析且包含 `role` / `verdict` / `summary` / `findings` 四个必填字段。
2. 任一专家报告包含 blocker 级问题时，最终裁决不得为无条件 `pass`（须为 `reject` 或 `needs_revision` 并列出阻塞项）。
3. 最终交付明确列出「已证实问题」「风险推测」「未验证事项」三类内容，不声称完成了未实际执行的编译或 NPU 测试。
