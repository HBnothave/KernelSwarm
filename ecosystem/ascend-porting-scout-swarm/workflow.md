# 协作流程：PyTorch/NumPy 算子迁移侦察蜂群

## Overview

Leader 接收任务材料并分派给各专家角色；各专家独立产出 JSON 报告，最后由门禁角色（`porting-scout-lead`）综合所有报告给出最终裁决。

```mermaid
graph TD
    L[Leader 接收并整理输入材料] --> R1
    L --> R2
    L --> R3
    R1["semantic-decomposer"] --> G
    R2["dtype-broadcast-auditor"] --> G
    R3["ascend-api-mapper"] --> G
    R4["porting-scout-lead"] --> G
    G["porting-scout-lead 输出最终门禁结论"] --> Z[向用户汇报结论与遗留问题]
```

## Detailed Steps

### 步骤 1: 数学语义拆解员（semantic-decomposer）
- **执行者**: semantic-decomposer
- **输入**: 原始材料
- **输出**: `semantic_spec.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 2: 类型与广播审计员（dtype-broadcast-auditor）
- **执行者**: dtype-broadcast-auditor
- **输入**: 原始材料、前序公开参数约束
- **输出**: `constraint_audit.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 3: Ascend C API 映射员（ascend-api-mapper）
- **执行者**: ascend-api-mapper
- **输入**: 原始材料、前序公开参数约束
- **输出**: `api_mapping.json`
- **方式**: 并行
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions
### 步骤 4: 迁移侦察负责人（porting-scout-lead）
- **执行者**: porting-scout-lead
- **输入**: 原始材料、前序公开参数约束
- **输出**: `porting_plan.json`
- **方式**: 串行汇总
- **质量门控**: 输出必须为合法 JSON 且包含 verdict / findings / summary，缺证据项列入 open_questions

## Acceptance Criteria

1. 每个角色对应的输出文件均存在、JSON 可解析且包含 `role` / `verdict` / `summary` / `findings` 四个必填字段。
2. 任一专家报告包含 blocker 级问题时，最终裁决不得为无条件 `pass`（须为 `reject` 或 `needs_revision` 并列出阻塞项）。
3. 最终交付明确列出「已证实问题」「风险推测」「未验证事项」三类内容，不声称完成了未实际执行的编译或 NPU 测试。
