# 协作流程

## Overview

```mermaid
graph TD
    L[Leader 接收算子需求] --> S[spec 规格校验]
    S --> P[prior 先验检索]
    P --> D[design 设计确认]
    D --> A{人工审批}
    A -- 拒绝 --> X[停止并保留现场]
    A -- 批准 --> I[implement 实现生成]
    I --> V[verify 精度门禁]
    V -- 失败 --> X
    V -- 通过 --> O[optimize 候选比较]
    O --> DL[deliver 交付]
    DL --> R[Leader 返回产物与证据]
```

## Detailed Steps

### 步骤 1:规格校验
- **执行者**: spec
- **输入**: 用户算子需求
- **输出**: `spec.json`
- **方式**: 串行
- **质量门控**: 不属于 Add / ReLU / GELU、等形状 FP32、1–6 维、元素数 ≤ 4,194,304 的形式立即拒绝，不进入后续步骤

### 步骤 2:先验检索
- **执行者**: prior
- **输入**: `spec.json`
- **输出**: `repository_references.json`
- **方式**: 串行
- **质量门控**: 引用必须带固定 commit 与 blob SHA；不得执行外部仓库代码

### 步骤 3:设计确认
- **执行者**: design
- **输入**: `spec.json` + `repository_references.json`
- **输出**: `design.json`（分块、对齐、尾块策略、候选范围）
- **方式**: 串行
- **质量门控**: 进入人工审批；未批准或拒绝时停止，保留现场

### 步骤 4:实现生成
- **执行者**: implement
- **输入**: `spec.json` + `design.json`
- **输出**: `reference.py`、`candidate.py`、Ascend C 工程骨架
- **方式**: 串行
- **质量门控**: 参考必须以 FP64 独立计算，禁止用候选自证

### 步骤 5:精度门禁
- **执行者**: verify
- **输入**: 候选实现 + `spec.json`
- **输出**: `precision.json`
- **方式**: 串行
- **质量门控**: 覆盖 1 / 7 / 8 / 15 / 16 / 31 / 32 / 33 / 127 / 255 / 256 / 257 / 1023 / 1024 / 1025 与目标规模；判据 `abs(actual-reference) <= atol + rtol * abs(reference)`；失败即停止

### 步骤 6:性能比较
- **执行者**: optimize
- **输入**: `precision.json` 中通过的候选
- **输出**: `benchmark.json`
- **方式**: 串行
- **质量门控**: 仅对通过精度的候选预热 3 次、采样 9 次取中位数，保留全部样本

### 步骤 7:交付
- **执行者**: deliver
- **输入**: 全部产物
- **输出**: `manifest.json` 与经验记录
- **方式**: 串行
- **质量门控**: 只有七阶段完整完成且精度通过的任务才写入经验

## Acceptance Criteria

- 七个阶段按序完成，各步产物齐全
- `precision.json` 的 `passed` 为 true，且用例覆盖边界规模
- `benchmark.json` 给出基线→最佳的对比，且只含精度通过的候选
- `manifest.json` 逐文件哈希可校验
- 审批记录、失败现场、取消状态均可追溯
