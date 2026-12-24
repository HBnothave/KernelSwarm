# 协作流程：Tiling 参数联合会审蜂群

## Overview

Leader 接收任务材料并分派给各专家角色；各专家独立产出 JSON 报告，最后由门禁角色（`tiling-gate-lead`）综合所有报告给出最终裁决。

```mermaid
graph TD
    L[Leader 接收并整理输入材料] --> R1
    L --> R2
    L --> R3
    R1["ub-budget-analyst"] --> G
    R2["align-tail-auditor"] --> G
    R3["multicore-planner"] --> G
    R4["tiling-gate-lead"] --> G
    G["tiling-gate-lead 输出最终门禁结论"] --> Z[向用户汇报结论与遗留问题]
```

## Detailed Steps

### 步骤 1: UB 容量与缓冲复核员（ub-budget-analyst）
- **执行者**: ub-budget-analyst
- **输入**: 原始材料
- **输出**: `ub_budget_report.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 2: 对齐与尾块审计员（align-tail-auditor）
- **执行者**: align-tail-auditor
- **输入**: 原始材料、前序公开参数约束
- **输出**: `align_tail_report.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 3: 多核切分规划员（multicore-planner）
- **执行者**: multicore-planner
- **输入**: 原始材料、前序公开参数约束
- **输出**: `multicore_plan.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 4: Tiling 会审门禁长（tiling-gate-lead）
- **执行者**: tiling-gate-lead
- **输入**: 原始材料、前序公开参数约束
- **输出**: `tiling_verdict.json`
- **方式**: 串行汇总
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions

## Acceptance Criteria

1. 每个角色对应的输出文件均存在、JSON 可解析且包含 `role` / `verdict` / `summary` / `findings` 四个必填字段。
2. 任一专家报告包含 blocker 级问题时，最终裁决不得为无条件 `pass`（须为 `reject` 或 `needs_revision` 并列出阻塞项）。
3. 最终交付明确列出「已证实问题」「风险推测」「未验证事项」三类内容，不声称完成了未实际执行的编译或 NPU 测试。
