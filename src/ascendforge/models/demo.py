"""V2 增量领域模型：演示资产类（T12.1，design 6.4.2）。

Storyboard / StoryboardSegment / DemoAsset（asset_kind: video|frame_playback|data_only,
duration_s ≤180）。
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class AssetKind(str, Enum):
    VIDEO = "video"
    FRAME_PLAYBACK = "frame_playback"
    DATA_ONLY = "data_only"


class StoryboardSegment(BaseModel):
    stage: str
    start_s: float = Field(ge=0)
    end_s: float = Field(ge=0)
    key_visual: str = ""

    @field_validator("end_s")
    @classmethod
    def _end_after_start(cls, v: float, info) -> float:
        if v < (info.data.get("start_s") or 0):
            raise ValueError("end_s 必须 ≥ start_s")
        return v


class Storyboard(BaseModel):
    segments: list[StoryboardSegment]
    total_seconds: float = Field(default=180, le=180)
    script_path: str = ""

    @property
    def duration_s(self) -> float:
        return sum(s.end_s - s.start_s for s in self.segments)


class DemoAsset(BaseModel):
    asset_kind: AssetKind
    path: str = ""
    duration_s: float = Field(le=180)
    fallback_note: str = ""
    script_consistent: bool = True

    @field_validator("duration_s")
    @classmethod
    def _duration_le_180(cls, v: float) -> float:
        if v > 180:
            raise ValueError("DemoAsset.duration_s 必须 ≤180")
        return v

__all__ = ["AssetKind", "StoryboardSegment", "Storyboard", "DemoAsset"]