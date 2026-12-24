---
name: swarmskill-lint
description: 按 5 文件规范校验一个 Swarm Skill 目录：SKILL.md 的 kind/roles、roles/*.md 的五个章节、workflow.md 的 mermaid 图、bind.md 三节、dependencies.yaml 的 skills/tools 段。
---

# Swarm Skill 结构检查 (swarmskill-lint)

发布前先跑一遍：检查目录是否包含规范要求的 5 个部件、角色 id 与文件名是否对应、章节是否齐全。

## 何时使用

- 自己写了或改了一个 Swarm Skill，想在提交到 Agentic Hub 之前自检
- 收到别人的 Swarm Skill 包，想确认结构是否符合规范

## 输入

一个 Swarm Skill 目录路径（目录名即 `name`）。

## 输出

```json
{"ok": true, "errors": [], "warnings": [], "roles": ["spec","prior"], "files": [ ... ]}
```

有错误时退出码 1。

## 用法

```bash
python lint.py ../ascend-op-swarm
```

## 检查项

- 必备部件：`SKILL.md`、`workflow.md`、`bind.md`、`dependencies.yaml`、`roles/*.md`
- frontmatter：`name` 与目录名一致、`kind: swarm-skill`、`roles` ≥2 且 `id` 唯一
- 每个角色含 5 个章节：Identity / Success Criteria / Boundary / Output Schema / Inline Persona for Teammate
- `roles/*.md` 文件名与 `roles[].id` 一一对应
- `workflow.md` 含 `## Overview`、`## Detailed Steps`、`## Acceptance Criteria` 与 mermaid 代码块
- `bind.md` 含三节：Resource Constraints / Behavioral Constraints / Failure Handling
- `dependencies.yaml` 含 `skills:` 与 `tools:` 段

## 限制

- 只做结构检查，不检查内容质量或实际可运行性
- 不联网、不调用 Hub 接口

## 使用示例

```bash
python lint.py ../ascend-op-swarm
```

对仓库内置 7 角色蜂群实测输出（节选，退出码 0）：

```json
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "roles": ["spec", "prior", "design", "implement", "verify", "optimize", "deliver"]
}
```
