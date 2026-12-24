---
name: ascend-porting-scout-swarm
version: 1.0.0
author: 天空属于哈夫卡 (HBnothave)
description: |
  把一段 PyTorch 或 NumPy 算子语义迁移到 Ascend C 前先做可行性侦察：拆解数学语义、识别广播/数据类型/数值稳定性风险、匹配 Ascend C 向量 API 模式并给出迁移工作量与门禁建议。
  Use when 需要对昇腾算子开发中「PyTorch/NumPy 算子迁移侦察蜂群」环节做多专家交叉审查、避免单一视角遗漏时。
  Do NOT use for 直接宣称 NPU 实测结果或绕过人工代码确认自动上板修改生产环境。
kind: swarm-skill
roles:
  - id: semantic-decomposer
    kind: ai_agent
    purpose: 把框架代码还原为张量维度、逐元素/广播/归约关系与精确公式
    skills: []
    tools: []
  - id: dtype-broadcast-auditor
    kind: ai_agent
    purpose: 识别 FP16/BF16 精度风险、隐式广播、除零与溢出边界条件
    skills: []
    tools: []
  - id: ascend-api-mapper
    kind: ai_agent
    purpose: 将语义映射到候选 Ascend C Vector API（如 Add/Sub/Muls/Abs/Exp 等）并标注不确定项
    skills: []
    tools: []
  - id: porting-scout-lead
    kind: ai_agent
    purpose: 综合可行性分级（可直接实现/需额外设计/暂不建议），给出最小验证集
    skills: []
    tools: []
---

# PyTorch/NumPy 算子迁移侦察蜂群 (ascend-porting-scout-swarm)

把一段 PyTorch 或 NumPy 算子语义迁移到 Ascend C 前先做可行性侦察：拆解数学语义、识别广播/数据类型/数值稳定性风险、匹配 Ascend C 向量 API 模式并给出迁移工作量与门禁建议。

## Roles

| id | 名称 | 职责 | 输出文件 |
|---|---|---|---|
| `semantic-decomposer` | 数学语义拆解员 | 把框架代码还原为张量维度、逐元素/广播/归约关系与精确公式 | `semantic_spec.json` |
| `dtype-broadcast-auditor` | 类型与广播审计员 | 识别 FP16/BF16 精度风险、隐式广播、除零与溢出边界条件 | `constraint_audit.json` |
| `ascend-api-mapper` | Ascend C API 映射员 | 将语义映射到候选 Ascend C Vector API（如 Add/Sub/Muls/Abs/Exp 等）并标注不确定项 | `api_mapping.json` |
| `porting-scout-lead` | 迁移侦察负责人 | 综合可行性分级（可直接实现/需额外设计/暂不建议），给出最小验证集 | `porting_plan.json` |

## Workflow

1. **semantic-decomposer**：把框架代码还原为张量维度、逐元素/广播/归约关系与精确公式，写出 `semantic_spec.json`
2. **dtype-broadcast-auditor**：识别 FP16/BF16 精度风险、隐式广播、除零与溢出边界条件，写出 `constraint_audit.json`
3. **ascend-api-mapper**：将语义映射到候选 Ascend C Vector API（如 Add/Sub/Muls/Abs/Exp 等）并标注不确定项，写出 `api_mapping.json`
4. **porting-scout-lead**：综合可行性分级（可直接实现/需额外设计/暂不建议），给出最小验证集，写出 `porting_plan.json`

## 输入与输出

- **输入**：用户提供的算子上下文材料（需求描述、候选参数、源码片段、测试/精度/基准 JSON 证据或交付摘要），建议落盘为 UTF-8 文件后传入路径。
- **输出**：各角色独立的 JSON 报告（见上表）以及最后一份门禁结论 JSON；结论中必须区分「已由证据证实的发现」「基于经验的风险推测」「仍需真实环境验证的事项」。

## 运行与依赖

依赖 openJiuwen Swarm / 支持 `kind: swarm-skill` 的蜂群运行时（内置 `readFile` / `writeFile` 文件读写工具，无需外部 API Key 或第三方连接器）。

## 使用场景示例

给出函数 `def f(x, y): return torch.where(x > y, torch.sigmoid(x), torch.relu(y))` 与输入 `float32 [32, 4096]`，让蜂群判断其中逐元素比较分支、sigmoid 与 relu 组合的迁移边界，并产出显式无广播的测试形状清单。

本包为 SwarmSkill 编排技能（`kind: swarm-skill`），在支持 `swarm-skill` 的 Agent 宿主中加载后由 4 个角色按 `workflow.md` 协同执行；包结构与角色定义已通过本地 lint 实测（见下节结果）。
