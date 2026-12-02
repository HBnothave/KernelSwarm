"""模板读取与校验 `TemplateSchemaLoader`（T10.1，spec 5.7.3-2）。

产出字段模式（页码 + 语义键 + 形状名）与版本指纹；结构不符时停止填充并报警。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from pptx import Presentation


@dataclass
class TemplateField:
    slide: int          # 1-based 页码
    shape: str          # 形状名
    key: str            # 语义键


# 中/英模板共用的字段模式（幻灯片 5/6/7 为附录，不改动）
FIELD_SCHEMA: list[TemplateField] = [
    TemplateField(1, "标题 1", "title"),
    TemplateField(2, "副标题 1", "creative_name"),
    TemplateField(2, "矩形 20", "description"),
    TemplateField(2, "矩形 22", "theme"),
    TemplateField(2, "矩形 23", "scenario"),
    TemplateField(3, "矩形 13", "plan_details"),
    TemplateField(3, "矩形 12", "plan_advantages"),
    TemplateField(3, "矩形 11", "technical_dependencies"),
    TemplateField(4, "矩形 2", "demo"),
]


@dataclass
class TemplateSchema:
    path: str
    slide_count: int
    fields: list[TemplateField] = field(default_factory=list)
    fingerprint: str = ""
    warnings: list[str] = field(default_factory=list)

    def key_set(self) -> set[str]:
        return {f.key for f in self.fields}


def _fingerprint(slide_count: int, present: list[tuple[int, str]]) -> str:
    raw = f"{slide_count}|" + "|".join(f"{s}:{n}" for s, n in sorted(present))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


class TemplateSchemaLoader:
    def load_template_schema(self, path: str | Path,
                             expected: list[TemplateField] | None = None) -> TemplateSchema:
        expected = expected or FIELD_SCHEMA
        prs = Presentation(str(path))
        slide_count = len(prs.slides)
        warnings: list[str] = []
        present: list[tuple[int, str]] = []

        for field in expected:
            if field.slide > slide_count:
                warnings.append(f"模板缺少第 {field.slide} 页，字段 {field.key} 将跳过")
                continue
            shape_names = {sh.name for sh in prs.slides[field.slide - 1].shapes}
            if field.shape in shape_names:
                present.append((field.slide, field.shape))
            else:
                warnings.append(
                    f"第 {field.slide} 页未找到形状 '{field.shape}'（字段 {field.key}）"
                )

        schema = TemplateSchema(
            path=str(path), slide_count=slide_count, fields=expected,
            fingerprint=_fingerprint(slide_count, present), warnings=warnings,
        )
        if warnings:
            # 结构不符：停止填充由调用方依据 warnings 决定（spec 5.7.3-2）
            pass
        return schema

    @staticmethod
    def is_compatible(schema: TemplateSchema, reference: TemplateSchema) -> bool:
        return schema.fingerprint == reference.fingerprint