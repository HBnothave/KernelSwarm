"""多智能体路由 `MultiAgentBus`（T8.3，spec 5.5.1-4）。

路由需求解析 / 代码生成 / 验证 / 调优 / 材料子角色协作，并汇总结果。
轻量实现：以注册的角色处理器模拟多角色分工，可对接 openJiuwen 多智能体底座。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

RoleFn = Callable[[dict[str, object]], dict[str, object]]

DEFAULT_ROLES = ("requirement", "codegen", "verification", "tuning", "material")


@dataclass
class MultiAgentBus:
    _roles: dict[str, RoleFn] = field(default_factory=dict)
    history: list[tuple[str, str]] = field(default_factory=list)

    def register(self, role: str, fn: RoleFn) -> None:
        self._roles[role] = fn

    def roles(self) -> list[str]:
        return list(self._roles)

    def dispatch(self, role: str, context: dict[str, object]) -> dict[str, object]:
        if role not in self._roles:
            self.history.append((role, "missing"))
            return {"status": "missing_role", "role": role}
        result = self._roles[role](context)
        self.history.append((role, str(result.get("status", "ok"))))
        return result

    def run_chain(self, roles: list[str], context: dict[str, object]) -> dict[str, object]:
        """按角色顺序协作，前一角色输出并入上下文，最终汇总。"""
        merged: dict[str, object] = dict(context)
        for role in roles:
            out = self.dispatch(role, merged)
            merged.update(out)
            if out.get("status") == "failed":
                break
        return merged