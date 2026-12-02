"""演示降级模式 `DemoFallback`（T9.3，spec 5.6.3）。

超时或环境不可用时切换预生成/预录制结果回放，保证 Demo 不中断。
"""

from __future__ import annotations

import json
from pathlib import Path

from ascendforge.config.settings import Settings
from ascendforge.gateway.env_probe import probe_environment


class DemoFallback:
    def __init__(self, settings: Settings, replay_path: str | Path = "materials/demo_replay.json") -> None:
        self.settings = settings
        self.replay_path = Path(replay_path)

    def should_fallback(self) -> tuple[bool, str]:
        """判断是否应降级：real 模式且环境不可用，或超时风险。"""
        if self.settings.run.mode != "real":
            return True, "dry_run 模式：使用回放结果（spec 5.6.3）"
        report = probe_environment(self.settings)
        if not report.all_available:
            return True, f"环境不可用：{report.issues[0] if report.issues else '工具缺失'}，切换回放"
        return False, "环境就绪，走真实路径"

    def replay(self) -> dict[str, object]:
        if self.replay_path.exists():
            return json.loads(self.replay_path.read_text(encoding="utf-8"))
        return {"mode": "synthetic", "steps": ["generate", "compile", "verify", "tune"],
                "note": "无预录制文件，返回合成演示步骤"}