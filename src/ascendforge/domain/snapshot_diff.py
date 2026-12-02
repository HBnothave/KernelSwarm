"""回归一致性差分（T6.5，spec 5.3.1-4）。

每次验证生成结果快照并与上一版本差分，展示精度与状态差异。
"""

from __future__ import annotations

from ascendforge.models.project import OperatorProject, SnapshotDiff


class SnapshotDiffer:
    def __init__(self) -> None:
        self._snapshots: dict[str, OperatorProject] = {}

    def snapshot(self, project: OperatorProject) -> SnapshotDiff | None:
        """保存当前工程快照；若已有上一版本则返回差分。"""
        prev = self._snapshots.get(project.name)
        self._snapshots[project.name] = project.model_copy(deep=True)
        if prev is None:
            return None
        return project.diff_against(prev)

    def has_previous(self, name: str) -> bool:
        return name in self._snapshots