"""任务与记忆模型（T2.4）：智能体任务记录、节点状态、经验条目。"""

from __future__ import annotations

import time
from enum import Enum

from pydantic import BaseModel, Field


class NodeStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


class ExperienceEntry(BaseModel):
    """经验条目：键（错误特征/瓶颈类型）-> 处置方案（spec 5.5.1-3）。"""

    key: str
    kind: str = "diagnosis"          # diagnosis | bottleneck
    solution: str = ""
    hits: int = 0
    created_at: float = Field(default_factory=time.time)


class StageRecord(BaseModel):
    name: str
    status: NodeStatus = NodeStatus.PENDING
    detail: str = ""
    duration_ms: float = 0.0


class AgentTaskRecord(BaseModel):
    """一次主编排任务的记录（spec 5.5.1-1/4）。"""

    task_id: str
    goal: str = ""
    stages: list[StageRecord] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.time)

    def status_of(self, name: str) -> NodeStatus:
        for s in self.stages:
            if s.name == name:
                return s.status
        return NodeStatus.PENDING

    def set_stage(self, name: str, status: NodeStatus, detail: str = "", duration_ms: float = 0.0) -> None:
        for s in self.stages:
            if s.name == name:
                s.status, s.detail, s.duration_ms = status, detail, duration_ms
                return
        self.stages.append(StageRecord(name=name, status=status, detail=detail, duration_ms=duration_ms))

    def completed_stages(self) -> list[str]:
        return [s.name for s in self.stages if s.status == NodeStatus.DONE]