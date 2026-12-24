---
name: ascend-delivery-pack-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  面向昇腾算子竞赛与工程交付的打包前核验蜂群：材料清单完整性、证据自洽性（精度报告/基准报告/spec 一致）、哈希与版本锚定、可复现步骤审查，最终给出 can_submit 结论。
  Use when 需要对昇腾算子开发中「算子交付材料核验蜂群」环节做多专家交叉审查、避免单一视角遗漏时。
  Do NOT use for 直接宣称 NPU 实测结果或绕过人工代码确认自动上板修改生产环境。
kind: swarm-skill
roles:
  - id: manifest-checker
    kind: ai_agent
    purpose: 对照必交清单核对文件是否存在、命名是否规范、SHA256 摘要格式是否合法
    skills: []
    tools: []
  - id: evidence-auditor
    kind: ai_agent
    purpose: 核对 spec 算子/形状与精度报告、基准报告中的算子/精度通过状态是否一致
    skills: []
    tools: []
  - id: repro-reviewer
    kind: ai_agent
    purpose: 审查 README 中的环境说明、依赖版本、执行命令与预期输出是否足够第三方复跑
    skills: []
    tools: []
  - id: pack-gate-lead
    kind: ai_agent
    purpose: 汇总 can_submit 布尔结论与阻塞项清单，拒绝把 CPU 结果包装成 NPU 上板实测
    skills: []
    tools: []
---

# 算子交付材料核验蜂群 (ascend-delivery-pack-swarm)

面向昇腾算子竞赛与工程交付的打包前核验蜂群：材料清单完整性、证据自洽性（精度报告/基准报告/spec 一致）、哈希与版本锚定、可复现步骤审查，最终给出 can_submit 结论。

## Roles

| id | 名称 | 职责 | 输出文件 |
|---|---|---|---|
| `manifest-checker` | 清单完整性检查员 | 对照必交清单核对文件是否存在、命名是否规范、SHA256 摘要格式是否合法 | `manifest_audit.json` |
| `evidence-auditor` | 证据自洽审计员 | 核对 spec 算子/形状与精度报告、基准报告中的算子/精度通过状态是否一致 | `evidence_audit.json` |
| `repro-reviewer` | 可复现性评审员 | 审查 README 中的环境说明、依赖版本、执行命令与预期输出是否足够第三方复跑 | `repro_review.json` |
| `pack-gate-lead` | 交付门禁长 | 汇总 can_submit 布尔结论与阻塞项清单，拒绝把 CPU 结果包装成 NPU 上板实测 | `submit_decision.json` |

## Workflow

1. **manifest-checker**：对照必交清单核对文件是否存在、命名是否规范、SHA256 摘要格式是否合法，写出 `manifest_audit.json`
2. **evidence-auditor**：核对 spec 算子/形状与精度报告、基准报告中的算子/精度通过状态是否一致，写出 `evidence_audit.json`
3. **repro-reviewer**：审查 README 中的环境说明、依赖版本、执行命令与预期输出是否足够第三方复跑，写出 `repro_review.json`
4. **pack-gate-lead**：汇总 can_submit 布尔结论与阻塞项清单，拒绝把 CPU 结果包装成 NPU 上板实测，写出 `submit_decision.json`

## 输入与输出

- **输入**：用户提供的算子上下文材料（需求描述、候选参数、源码片段、测试/精度/基准 JSON 证据或交付摘要），建议落盘为 UTF-8 文件后传入路径。
- **输出**：各角色独立的 JSON 报告（见上表）以及最后一份门禁结论 JSON；结论中必须区分「已由证据证实的发现」「基于经验的风险推测」「仍需真实环境验证的事项」。

## 运行与依赖

依赖 openJiuwen Swarm / 支持 `kind: swarm-skill` 的蜂群运行时（内置 `readFile` / `writeFile` 文件读写工具，无需外部 API Key 或第三方连接器）。

## 使用场景示例

给出一组交付材料摘要：spec 写 `Add [8,1024] fp32`、精度报告写 `GELU [8,1024]` 且 `passed=true`、基准报告 `scope=cpu` 但 README 声称“910B 上板加速 5 倍”、缺 SHA256 清单；要求蜂群给出 can_submit=false 并列出全部阻塞原因。

本包为 SwarmSkill 编排技能（`kind: swarm-skill`），在支持 `swarm-skill` 的 Agent 宿主中加载后由 4 个角色按 `workflow.md` 协同执行；包结构与角色定义已通过本地 lint 实测（见下节结果）。
