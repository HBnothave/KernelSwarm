---
name: ascend-precision-triage-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  当算子输出超差时组织四方联合归因：测试输入生成器审计、FP64 独立参考复核、混合容差与分布统计核验、归因门禁汇总，避免盲目放宽容差掩盖真实 bug。
  Use when 需要对昇腾算子开发中「算子精度超差归因蜂群」环节做多专家交叉审查、避免单一视角遗漏时。
  Do NOT use for 直接宣称 NPU 实测结果或绕过人工代码确认自动上板修改生产环境。
kind: swarm-skill
roles:
  - id: input-gen-auditor
    kind: ai_agent
    purpose: 审查随机种子、分布范围、极端值/特殊值（NaN/Inf/零除）与边界形状覆盖
    skills: []
    tools: []
  - id: reference-verifier
    kind: ai_agent
    purpose: 用更高精度独立公式重算 golden，排除参考实现本身精度不足或语义错配（如 erf/tanh 版 GELU）
    skills: []
    tools: []
  - id: tolerance-statistician
    kind: ai_agent
    purpose: 按 |a-r|<=atol+rtol*|r| 统计违例率、位置分布（是否集中在尾块/通道边界）
    skills: []
    tools: []
  - id: triage-lead
    kind: ai_agent
    purpose: 综合判断属于实现 bug、参考问题、测试分布问题还是容差不合理，给出修复优先级
    skills: []
    tools: []
---

# 算子精度超差归因蜂群 (ascend-precision-triage-swarm)

当算子输出超差时组织四方联合归因：测试输入生成器审计、FP64 独立参考复核、混合容差与分布统计核验、归因门禁汇总，避免盲目放宽容差掩盖真实 bug。

## Roles

| id | 名称 | 职责 | 输出文件 |
|---|---|---|---|
| `input-gen-auditor` | 输入生成审计员 | 审查随机种子、分布范围、极端值/特殊值（NaN/Inf/零除）与边界形状覆盖 | `input_audit.json` |
| `reference-verifier` | FP64 参考复核员 | 用更高精度独立公式重算 golden，排除参考实现本身精度不足或语义错配（如 erf/tanh 版 GELU） | `reference_check.json` |
| `tolerance-statistician` | 容差与统计核验员 | 按 |a-r|<=atol+rtol*|r| 统计违例率、位置分布（是否集中在尾块/通道边界） | `error_stats.json` |
| `triage-lead` | 归因裁决长 | 综合判断属于实现 bug、参考问题、测试分布问题还是容差不合理，给出修复优先级 | `triage_decision.json` |

## Workflow

1. **input-gen-auditor**：审查随机种子、分布范围、极端值/特殊值（NaN/Inf/零除）与边界形状覆盖，写出 `input_audit.json`
2. **reference-verifier**：用更高精度独立公式重算 golden，排除参考实现本身精度不足或语义错配（如 erf/tanh 版 GELU），写出 `reference_check.json`
3. **tolerance-statistician**：按 |a-r|<=atol+rtol*|r| 统计违例率、位置分布（是否集中在尾块/通道边界），写出 `error_stats.json`
4. **triage-lead**：综合判断属于实现 bug、参考问题、测试分布问题还是容差不合理，给出修复优先级，写出 `triage_decision.json`

## 输入与输出

- **输入**：用户提供的算子上下文材料（需求描述、候选参数、源码片段、测试/精度/基准 JSON 证据或交付摘要），建议落盘为 UTF-8 文件后传入路径。
- **输出**：各角色独立的 JSON 报告（见上表）以及最后一份门禁结论 JSON；结论中必须区分「已由证据证实的发现」「基于经验的风险推测」「仍需真实环境验证的事项」。

## 运行与依赖

依赖 openJiuwen Swarm / 支持 `kind: swarm-skill` 的蜂群运行时（内置 `readFile` / `writeFile` 文件读写工具，无需外部 API Key 或第三方连接器）。

## 使用场景示例

某 `gelu` 候选在 `[8, 8191]`（非 8 倍数尾块）出现约 0.7% 元素超差，违例全部集中在每行末尾 63 个元素附近，max_abs_error 为 0.03；要求蜂群判断更像尾块搬运/补齐问题还是 erf/tanh 语义不一致，并设计 5 个定位实验。

本包为 SwarmSkill 编排技能（`kind: swarm-skill`），在支持 `swarm-skill` 的 Agent 宿主中加载后由 4 个角色按 `workflow.md` 协同执行；包结构与角色定义已通过本地 lint 实测（见下节结果）。
