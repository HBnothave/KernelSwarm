"""CANN 工具统一入口 `CannToolGateway`（T4.3）。

封装 msopgen / 编译器 / msOpST / msprof / aoe / atc 为受控工具，返回统一结构体
（状态、结构化数据、原始日志）。dry_run 模式回放确定性结果，保证离线/Demo 可跑。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from ascendforge.config.settings import Settings
from ascendforge.gateway.command_runner import CommandRunner
from ascendforge.gateway.error_classifier import classify_failure

SUPPORTED_TOOLS = ("msopgen", "compiler", "msopst", "msprof", "aoe", "atc")


@dataclass
class ToolResult:
    tool: str
    status: str                       # ok | failed | timeout | blocked
    data: dict[str, object] = field(default_factory=dict)
    raw_log: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _seeded(tool: str, args: list[str]) -> int:
    digest = hashlib.sha256((tool + "|" + "|".join(args)).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


@dataclass
class CannToolGateway:
    """六类 CANN 工具的受控调用入口。"""

    settings: Settings
    runner: CommandRunner = field(init=False)

    def __post_init__(self) -> None:
        self.runner = CommandRunner(
            allowlist=self.settings.exec.allowlist,
            default_timeout=self.settings.exec.timeout,
            dry_run=self.settings.run.mode == "dry_run",
        )

    def invoke_cann_tool(self, tool: str, args: list[str]) -> ToolResult:
        if tool not in SUPPORTED_TOOLS:
            return ToolResult(tool=tool, status="blocked", raw_log=f"不支持的工具: {tool}")

        if self.settings.run.mode != "dry_run":
            return self._invoke_real(tool, args)
        return self._invoke_dry(tool, args)

    def _invoke_real(self, tool: str, args: list[str]) -> ToolResult:
        cmd = [tool, *args]
        res = self.runner.run(cmd)
        if res.blocked:
            return ToolResult(tool=tool, status="blocked", raw_log=res.stderr)
        if res.timeout:
            return ToolResult(tool=tool, status="timeout", raw_log=res.stderr)
        status = "ok" if res.ok else "failed"
        result = ToolResult(
            tool=tool, status=status,
            data={"exit_code": res.exit_code, "args": args},
            raw_log=res.stdout + ("\n" + res.stderr if res.stderr else ""),
        )
        if status == "failed":
            bucket, guide = classify_failure(res.stderr, res.exit_code)
            result.data["bucket"] = bucket
            result.data["guidance"] = guide
        return result

    def _invoke_dry(self, tool: str, args: list[str]) -> ToolResult:
        seed = _seeded(tool, args)
        data: dict[str, object]
        if tool == "msopgen":
            data = {"generated_files": ["op_host/add.cpp", "op_kernel/add.cpp", "add.json"]}
        elif tool == "compiler":
            data = {"object_file": "build/out/add.o", "warnings": 0}
        elif tool == "msopst":
            data = {"cases": 12, "max_abs_error": 1e-4 + (seed % 5) / 1e5}
        elif tool == "msprof":
            data = {
                "total_time_us": 120.0 + (seed % 60),
                "aicore_time_us": 80.0 + (seed % 30),
                "aiv_time_us": 30.0 + (seed % 20),
                "mte_time_us": 40.0 + (seed % 25),
            }
        elif tool == "aoe":
            data = {"best_total_us": 78.0 + (seed % 20), "tried": 12}
        else:  # atc
            data = {"om_file": "build/out/add.om"}
        data["dry_run"] = True
        return ToolResult(tool=tool, status="ok", data=data, raw_log=f"[dry-run] {tool} {' '.join(args)}")