"""工作区持久化层（T2.6）。

领域对象 JSON 落盘、加载、版本快照与差分；支持中断后从最近成功态恢复。
"""

from __future__ import annotations

import json
from pathlib import Path

from ascendforge.models.operator import OperatorSpec, TilingPlan
from ascendforge.models.project import OperatorProject


class Workspace:
    """以 `root/<operator>/v<version>.json` 保存版本化快照，`latest.json` 指向当前。"""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _op_dir(self, name: str) -> Path:
        d = self.root / name
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save(self, project: OperatorProject) -> str:
        op_dir = self._op_dir(project.name)
        payload = project.model_dump(mode="json")
        versioned = op_dir / f"v{project.version}.json"
        versioned.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        (op_dir / "latest.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return str(versioned)

    def load_latest(self, name: str) -> OperatorProject | None:
        latest = self.root / name / "latest.json"
        if not latest.exists():
            return None
        return OperatorProject(**json.loads(latest.read_text(encoding="utf-8")))

    def load_version(self, name: str, version: int) -> OperatorProject | None:
        f = self.root / name / f"v{version}.json"
        if not f.exists():
            return None
        return OperatorProject(**json.loads(f.read_text(encoding="utf-8")))

    def list_versions(self, name: str) -> list[int]:
        op_dir = self.root / name
        if not op_dir.exists():
            return []
        versions = []
        for p in op_dir.glob("v*.json"):
            try:
                versions.append(int(p.stem[1:]))
            except ValueError:
                continue
        return sorted(versions)

    def diff_versions(self, name: str, from_v: int) -> str:
        prev = self.load_version(name, from_v)
        cur = self.load_latest(name)
        if prev is None or cur is None:
            return "无法差分：缺少版本快照"
        return cur.diff_against(prev).summary

    def restore_latest(self, name: str) -> OperatorProject | None:
        """恢复最近成功快照（spec 4.2-2 中断可恢复）。"""
        versions = self.list_versions(name)
        if not versions:
            return None
        return self.load_version(name, versions[-1])

    @staticmethod
    def build_spec(payload: dict) -> OperatorSpec:
        return OperatorSpec(**payload)

    @staticmethod
    def build_tiling(payload: dict) -> TilingPlan:
        return TilingPlan(**payload)