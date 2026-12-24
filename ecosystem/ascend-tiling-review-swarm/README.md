# Tiling 参数联合会审蜂群

对一份 Ascend C 候选 Tiling 参数做多视角联合会审：UB 容量复核、32B 对齐与尾块审计、多核切分均衡检查与门禁汇总，输出 pass/reject 结论与修正建议。仅做静态约束审查，不伪造 NPU 性能数据。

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

> 给定 `elements=1048573`（非整除尾块）、`dtype=fp32`、候选 `tile=[4096, 2048]`、双缓冲 `buffers=2`、张量份数 `3`、UB `192KB`、核数 `20` 与 3 个候选方案，要求会审后挑出静态合规且尾块浪费最小的方案并说明理由。

（以上为角色协作场景示例；包结构已通过项目自带 `swarmskill-lint` 校验，本地使用 `swarmskill-lint`（目录：`ecosystem/swarmskill-lint`）实测本包结构校验输出：

```json
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "roles": [
    "ub-budget-analyst",
    "align-tail-auditor",
    "multicore-planner",
    "tiling-gate-lead"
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
