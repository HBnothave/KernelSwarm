---
name: ascend-tiling-review-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  对一份 Ascend C 候选 Tiling 参数做多视角联合会审：UB 容量复核、32B 对齐与尾块审计、多核切分均衡检查与门禁汇总，输出 pass/reject 结论与修正建议。仅做静态约束审查，不伪造 NPU 性能数据。
  Use when 需要对昇腾算子开发中「Tiling 参数联合会审蜂群」环节做多专家交叉审查、避免单一视角遗漏时。
  Do NOT use for 直接宣称 NPU 实测结果或绕过人工代码确认自动上板修改生产环境。
kind: swarm-skill
roles:
  - id: ub-budget-analyst
    kind: ai_agent
    purpose: 核算各缓冲份数与双缓冲倍数下 UB 占用、余量与是否溢出
    skills: []
    tools: []
  - id: align-tail-auditor
    kind: ai_agent
    purpose: 检查 tile 的 32B/数据类型对齐倍数、尾块补齐量与 DataCopyPad 搬运风险
    skills: []
    tools: []
  - id: multicore-planner
    kind: ai_agent
    purpose: 核对总块数、核数、每核块数与负载均衡偏差，识别空转核或单核过载
    skills: []
    tools: []
  - id: tiling-gate-lead
    kind: ai_agent
    purpose: 汇总三份报告并给出 pass/reject 与调整后的候选参数区间
    skills: []
    tools: []
---

# Tiling 参数联合会审蜂群 (ascend-tiling-review-swarm)

对一份 Ascend C 候选 Tiling 参数做多视角联合会审：UB 容量复核、32B 对齐与尾块审计、多核切分均衡检查与门禁汇总，输出 pass/reject 结论与修正建议。仅做静态约束审查，不伪造 NPU 性能数据。

## Roles

| id | 名称 | 职责 | 输出文件 |
|---|---|---|---|
| `ub-budget-analyst` | UB 容量与缓冲复核员 | 核算各缓冲份数与双缓冲倍数下 UB 占用、余量与是否溢出 | `ub_budget_report.json` |
| `align-tail-auditor` | 对齐与尾块审计员 | 检查 tile 的 32B/数据类型对齐倍数、尾块补齐量与 DataCopyPad 搬运风险 | `align_tail_report.json` |
| `multicore-planner` | 多核切分规划员 | 核对总块数、核数、每核块数与负载均衡偏差，识别空转核或单核过载 | `multicore_plan.json` |
| `tiling-gate-lead` | Tiling 会审门禁长 | 汇总三份报告并给出 pass/reject 与调整后的候选参数区间 | `tiling_verdict.json` |

## Workflow

1. **ub-budget-analyst**：核算各缓冲份数与双缓冲倍数下 UB 占用、余量与是否溢出，写出 `ub_budget_report.json`
2. **align-tail-auditor**：检查 tile 的 32B/数据类型对齐倍数、尾块补齐量与 DataCopyPad 搬运风险，写出 `align_tail_report.json`
3. **multicore-planner**：核对总块数、核数、每核块数与负载均衡偏差，识别空转核或单核过载，写出 `multicore_plan.json`
4. **tiling-gate-lead**：汇总三份报告并给出 pass/reject 与调整后的候选参数区间，写出 `tiling_verdict.json`

## 输入与输出

- **输入**：用户提供的算子上下文材料（需求描述、候选参数、源码片段、测试/精度/基准 JSON 证据或交付摘要），建议落盘为 UTF-8 文件后传入路径。
- **输出**：各角色独立的 JSON 报告（见上表）以及最后一份门禁结论 JSON；结论中必须区分「已由证据证实的发现」「基于经验的风险推测」「仍需真实环境验证的事项」。

## 运行与依赖

依赖 openJiuwen Swarm / 支持 `kind: swarm-skill` 的蜂群运行时（内置 `readFile` / `writeFile` 文件读写工具，无需外部 API Key 或第三方连接器）。

## 使用场景示例

给定 `elements=1048573`（非整除尾块）、`dtype=fp32`、候选 `tile=[4096, 2048]`、双缓冲 `buffers=2`、张量份数 `3`、UB `192KB`、核数 `20` 与 3 个候选方案，要求会审后挑出静态合规且尾块浪费最小的方案并说明理由。

本包为 SwarmSkill 编排技能（`kind: swarm-skill`），在支持 `swarm-skill` 的 Agent 宿主中加载后由 4 个角色按 `workflow.md` 协同执行；包结构与角色定义已通过本地 lint 实测（见下节结果）。
