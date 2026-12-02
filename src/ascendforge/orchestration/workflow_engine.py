"""工作流引擎 `WorkflowEngine`（T8.1，spec 5.5.1-1）。

按「生成→编译→验证→调优→报告」节点顺序执行并暴露节点状态；
支持状态回调、确认回调与断点恢复（spec 5.5.3-2）。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from ascendforge.models.task import AgentTaskRecord, NodeStatus

StageFn = Callable[[AgentTaskRecord], bool]


@dataclass
class WorkflowEngine:
    on_stage: Callable[[str, NodeStatus], None] | None = None
    _fns: dict[str, StageFn] = field(default_factory=dict)

    def add_stage(self, name: str, fn: StageFn) -> None:
        self._fns[name] = fn

    def run(self, record: AgentTaskRecord) -> AgentTaskRecord:
        for name, fn in self._fns.items():
            if record.status_of(name) == NodeStatus.DONE:
                continue  # 断点恢复：跳过已完成节点
            record.set_stage(name, NodeStatus.RUNNING)
            if self.on_stage:
                self.on_stage(name, NodeStatus.RUNNING)
            t0 = time.perf_counter()
            try:
                ok = fn(record)
            except Exception as exc:  # 节点异常不中断整体状态记录
                record.set_stage(name, NodeStatus.FAILED, str(exc),
                                 (time.perf_counter() - t0) * 1000.0)
                if self.on_stage:
                    self.on_stage(name, NodeStatus.FAILED)
                break
            status = NodeStatus.DONE if ok else NodeStatus.FAILED
            record.set_stage(name, status, "", (time.perf_counter() - t0) * 1000.0)
            if self.on_stage:
                self.on_stage(name, status)
            if not ok:
                break
        return record