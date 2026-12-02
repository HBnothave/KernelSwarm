"""命令执行器与白名单（T4.1 / T4.2）。

受控子进程执行：超时、重试、stdout/stderr/exit code 捕获；按 `exec.allowlist`
限制可执行命令，非白名单命令被拒绝并记录（spec 4.3-3）。
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from ascendforge.config.logging import get_logger


@dataclass
class CommandResult:
    cmd: list[str]
    exit_code: int = -1
    stdout: str = ""
    stderr: str = ""
    duration_ms: float = 0.0
    blocked: bool = False
    timeout: bool = False

    @property
    def ok(self) -> bool:
        return (not self.blocked) and (not self.timeout) and self.exit_code == 0


@dataclass
class CommandRunner:
    """受控命令执行器。"""

    allowlist: list[str] = field(default_factory=list)
    default_timeout: int = 300
    max_retries: int = 1
    dry_run: bool = True
    logger = get_logger("ascendforge.runner")

    def is_allowed(self, cmd: list[str]) -> bool:
        if not cmd:
            return False
        name = Path(cmd[0]).name.lower()
        return any(name == allowed.lower() for allowed in self.allowlist)

    def run(self, cmd: list[str], timeout: int | None = None) -> CommandResult:
        t0 = time.perf_counter()
        if not self.is_allowed(cmd):
            self.logger.warning(
                "blocked command",
                extra={"fields": {"cmd": cmd, "reason": "not in allowlist"}},
            )
            return CommandResult(cmd=cmd, blocked=True, stderr="命令不在白名单内（spec 4.3-3）")

        if self.dry_run:
            return CommandResult(
                cmd=cmd, exit_code=0, stdout=f"[dry-run] {' '.join(cmd)}",
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        attempts = 0
        last = CommandResult(cmd=cmd)
        while attempts <= self.max_retries:
            attempts += 1
            try:
                proc = subprocess.run(
                    cmd, capture_output=True, text=True,
                    timeout=timeout or self.default_timeout, check=False,
                )
                return CommandResult(
                    cmd=cmd, exit_code=proc.returncode, stdout=proc.stdout,
                    stderr=proc.stderr, duration_ms=(time.perf_counter() - t0) * 1000.0,
                )
            except subprocess.TimeoutExpired:
                last = CommandResult(
                    cmd=cmd, timeout=True, stderr="执行超时",
                    duration_ms=(time.perf_counter() - t0) * 1000.0,
                )
            except FileNotFoundError as exc:
                last = CommandResult(
                    cmd=cmd, exit_code=127, stderr=str(exc),
                    duration_ms=(time.perf_counter() - t0) * 1000.0,
                )
                break
        return last