#!/usr/bin/env python3
"""swarmskill-lint: check a Swarm Skill directory against the 5-file convention."""
import argparse
import json
import re
import sys
from pathlib import Path

ROLE_SECTIONS = ["## Identity", "## Success Criteria", "## Boundary", "## Output Schema", "## Inline Persona for Teammate"]
WORKFLOW_SECTIONS = ["## Overview", "## Detailed Steps", "## Acceptance Criteria"]
BIND_SECTIONS = ["## Resource Constraints", "## Behavioral Constraints", "## Failure Handling"]


def frontmatter(text: str) -> str:
    parts = text.split("---")
    return parts[1] if len(parts) >= 3 else ""


def lint(root: Path):
    root = Path(root)
    errors, warnings = [], []
    if not root.is_dir():
        return {"ok": False, "errors": [f"不是目录: {root}"], "warnings": [], "roles": [], "files": []}
    for name in ("SKILL.md", "workflow.md", "bind.md", "dependencies.yaml"):
        if not (root / name).exists():
            errors.append(f"缺少 {name}")
    role_files = sorted((root / "roles").glob("*.md")) if (root / "roles").is_dir() else []
    if not role_files:
        errors.append("缺少 roles/*.md")
    roles = []
    if (root / "SKILL.md").exists():
        fm = frontmatter((root / "SKILL.md").read_text("utf-8"))
        if not fm.strip():
            errors.append("SKILL.md 缺少 YAML frontmatter")
        name = None
        for line in fm.splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip()
        if not name:
            errors.append("缺少 name")
        elif name != root.name:
            errors.append(f"name ({name}) 与目录名 ({root.name}) 不一致")
        kind = None
        for line in fm.splitlines():
            if line.startswith("kind:"):
                kind = line.split(":", 1)[1].strip()
        if kind != "swarm-skill":
            errors.append(f"kind 应为 swarm-skill，实际为 {kind!r}")
        roles = [l.strip().split(":", 1)[1].strip() for l in fm.splitlines() if l.strip().startswith("- id:")]
        if len(roles) < 2:
            errors.append("roles 至少需要 2 个")
        if len(roles) != len(set(roles)):
            errors.append("roles id 有重复")
        if roles and sorted(roles) != [p.stem for p in role_files]:
            errors.append("roles/*.md 文件名与 roles[].id 不一致")
    for f in role_files:
        t = f.read_text("utf-8")
        for sec in ROLE_SECTIONS:
            if sec not in t:
                errors.append(f"{f.name} 缺少章节 {sec}")
        if "**Forbidden**" not in t or "**Mandatory**" not in t:
            warnings.append(f"{f.name} 未同时写 Forbidden / Mandatory")
    if (root / "workflow.md").exists():
        wf = (root / "workflow.md").read_text("utf-8")
        for sec in WORKFLOW_SECTIONS:
            if sec not in wf:
                errors.append(f"workflow.md 缺少 {sec}")
        if "```mermaid" not in wf:
            errors.append("workflow.md 缺少 mermaid 图")
    if (root / "bind.md").exists():
        bd = (root / "bind.md").read_text("utf-8")
        for sec in BIND_SECTIONS:
            if sec not in bd:
                errors.append(f"bind.md 缺少 {sec}")
    if (root / "dependencies.yaml").exists():
        dp = (root / "dependencies.yaml").read_text("utf-8")
        if "skills:" not in dp or "tools:" not in dp:
            errors.append("dependencies.yaml 需显式写 skills: 与 tools: 段")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "roles": roles,
            "files": sorted(p.name for p in root.iterdir()) if root.is_dir() else []}


def main(argv=None):
    p = argparse.ArgumentParser(description="Lint a Swarm Skill directory.")
    p.add_argument("root")
    args = p.parse_args(argv)
    result = lint(Path(args.root))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
