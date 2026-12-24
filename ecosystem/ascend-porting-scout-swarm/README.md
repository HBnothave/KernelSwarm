# PyTorch/NumPy 算子迁移侦察蜂群

把一段 PyTorch 或 NumPy 算子语义迁移到 Ascend C 前先做可行性侦察：拆解数学语义、识别广播/数据类型/数值稳定性风险、匹配 Ascend C 向量 API 模式并给出迁移工作量与门禁建议。

## 文件组成

- `SKILL.md`：主技能定义与角色清单
- `roles/*.md`：各专家角色的身份、边界、输出 Schema 与人设
- `workflow.md`：含 mermaid 图的协作流程与验收标准
- `bind.md`：资源约束、行为约束与异常处理
- `dependencies.yaml`：声明所需工具

## 依赖

兼容 `kind: swarm-skill` 的 openJiuwen 蜂群运行时；工具依赖仅为文件读写（`readFile`/`writeFile`）。

## 输入与输出

输入：自然语言需求 + 源码/参数/证据文件路径。输出：每个角色一份 JSON 报告及最终门禁结论 JSON。

## 使用示例

在支持 SwarmSkill 的 openJiuwen 客户端中导入本目录，输入：

> 给出函数 `def f(x, y): return torch.where(x > y, torch.sigmoid(x), torch.relu(y))` 与输入 `float32 [32, 4096]`，让蜂群判断其中逐元素比较分支、sigmoid 与 relu 组合的迁移边界，并产出显式无广播的测试形状清单。

（以上为角色协作场景示例；包结构已通过项目自带 `swarmskill-lint` 校验，本地使用 `swarmskill-lint`（目录：`ecosystem/swarmskill-lint`）实测本包结构校验输出：

```json
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "roles": [
    "semantic-decomposer",
    "dtype-broadcast-auditor",
    "ascend-api-mapper",
    "porting-scout-lead"
  ],
  "files": [
    "README.md",
    "SKILL.md",
    "bind.md",
    "dependencies.yaml",
    "roles",
    "workflow.md"
  ]
}
```

五文件结构校验 0 error / 0 warning 通过。SwarmSkill 本质是声明式多 Agent 协作编排包，运行效果由宿主模型按 `workflow.md` 与各角色 `Inline Persona` 协同执行，不虚构独立 CLI 输出。）

## 适用边界与诚实声明

蜂群做的是基于输入材料的结构化工程分析与评审，不会替代真实 CANN 编译或 NPU 上板测试；所有性能与精度结论以真实工具执行结果为准。
