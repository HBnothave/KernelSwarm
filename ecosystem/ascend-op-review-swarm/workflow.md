# 协作流程

## Overview

```mermaid
graph TD
    L[Leader 接收交付物] --> P[precision-reviewer 精度评审]
    L --> F[perf-reviewer 性能评审]
    P --> G{release-gate 汇总}
    F --> G
    G -- 两份均 pass --> A[accept：允许发布]
    G -- 任一 fail --> R[reject：列出缺失证据]
```

## Detailed Steps

### 步骤 1:分派评审
- **执行者**: Leader
- **输入**: precision.json、benchmark.json
- **输出**: 两份待评审材料
- **方式**: 并行
- **质量门控**: 缺少任一文件则直接 reject

### 步骤 2:精度评审
- **执行者**: precision-reviewer
- **输入**: precision.json
- **输出**: precision_review.json
- **方式**: 并行
- **质量门控**: 边界规模未覆盖视为 fail

### 步骤 3:性能评审
- **执行者**: perf-reviewer
- **输入**: benchmark.json（及 precision.json 中通过的候选集合）
- **输出**: perf_review.json
- **方式**: 并行
- **质量门控**: 对精度失败候选计时视为 fail

### 步骤 4:门禁汇总
- **执行者**: release-gate
- **输入**: 两份评审
- **输出**: release_decision.json
- **方式**: 串行
- **质量门控**: 两份皆 pass 才 accept

## Acceptance Criteria

- 两份评审文件齐全且 verdict 明确
- accept 时所有引用数值与原始 JSON 一致
- reject 时缺失项清单具体、可执行
