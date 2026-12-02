"""分层配置系统（T1.3 + T12.6 V2）。

读取并校验 CANN 版本、目标 SoC、运行模式、调优预算、LLM 提供方、执行超时、
命令白名单、V2 编排后端、演示资产、佐证材料配置。
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "default.yaml"


class CannConfig(BaseModel):
    version: str = "8.0.RC1"
    toolkit_home: str = ""


class TargetConfig(BaseModel):
    soc: str = "Ascend910B"


class RunConfig(BaseModel):
    mode: str = Field(default="dry_run", pattern="^(dry_run|real)$")
    workspace: str = "workspace"


class TuningConfig(BaseModel):
    budget: int = Field(default=20, ge=0)
    strategies: list[str] = Field(default_factory=lambda: ["tiling"])


class LLMConfig(BaseModel):
    provider: str = "stub"
    model: str = "ascendforge-stub"
    max_tokens: int = 2048


class ExecConfig(BaseModel):
    timeout: int = Field(default=300, gt=0)
    allowlist: list[str] = Field(default_factory=lambda: ["msopgen", "msopst", "msprof", "aoe", "atc"])


class DfxConfig(BaseModel):
    max_generation_seconds: int = 180
    max_pipeline_seconds: int = 600
    max_demo_seconds: int = 180
    redact_patterns: list[str] = Field(default_factory=list)


class OrchestrationConfig(BaseModel):
    backend: str = Field(default="builtin", pattern="^(builtin|workswarm)$")


class DemoConfig(BaseModel):
    limit_s: int = Field(default=180, le=180, gt=0)
    asset_preference: str = Field(default="video", pattern="^(video|frame_playback|data_only)$")


class EvidenceConfig(BaseModel):
    dir: str = "materials/evidence"
    capture_scope: str = Field(default="full", pattern="^(full|minimal)$")


class Settings(BaseModel):
    cann: CannConfig = Field(default_factory=CannConfig)
    target: TargetConfig = Field(default_factory=TargetConfig)
    run: RunConfig = Field(default_factory=RunConfig)
    tuning: TuningConfig = Field(default_factory=TuningConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    exec: ExecConfig = Field(default_factory=ExecConfig)
    dfx: DfxConfig = Field(default_factory=DfxConfig)
    orchestration: OrchestrationConfig = Field(default_factory=OrchestrationConfig)
    demo: DemoConfig = Field(default_factory=DemoConfig)
    evidence: EvidenceConfig = Field(default_factory=EvidenceConfig)

    @property
    def warnings(self) -> list[str]:
        warns: list[str] = []
        if not self.cann.version:
            warns.append("cann.version 未配置，已回退默认值 8.0.RC1")
        if self.run.mode == "real" and not self.cann.toolkit_home:
            warns.append("run.mode=real 但 cann.toolkit_home 为空，工具网关可能不可用")
        return warns


def load_settings(path: str | Path | None = None) -> Settings:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    data: dict = {}
    if cfg_path.exists():
        loaded = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"配置文件格式错误（应为映射）: {cfg_path}")
        data = loaded
    return Settings(**data)