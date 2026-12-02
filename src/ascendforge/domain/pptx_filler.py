"""PPTX 填充与导出 `PptxFiller`（T10.3，spec 5.7.6/5.7.10、4.5-4）。

按形状定位整体替换占位文本、保留段落与字体样式、跳过第 5/6 页、
溢出时自动调小字号，导出严格 7 页结构的中/英文提交文件。
"""

from __future__ import annotations

from copy import copy
from pathlib import Path

from pptx import Presentation
from pptx.text.text import TextFrame

from ascendforge.domain.template_schema import TemplateSchema

# 超过该字符数时按比例调小字号
_SHRINK_AT = 120
_MIN_FONT_PT = 9.0


def _capture_font(tf: TextFrame):  # type: ignore[no-untyped-def]
    for p in tf.paragraphs:
        for run in p.runs:
            f = run.font
            color = None
            try:
                if f.color is not None and f.color.type is not None:
                    color = copy(f.color.rgb)
            except Exception:
                color = None
            return {
                "name": f.name, "size": f.size, "bold": f.bold,
                "italic": f.italic, "color": color,
            }
    return {"name": None, "size": None, "bold": None, "italic": None, "color": None}


def _apply_font(run, font_attrs: dict, scale: float) -> None:  # type: ignore[no-untyped-def]
    f = run.font
    if font_attrs.get("name"):
        f.name = font_attrs["name"]
    if font_attrs.get("size") is not None:
        try:
            from pptx.util import Pt
            new_pt = max(_MIN_FONT_PT, font_attrs["size"].pt * scale)
            f.size = Pt(new_pt)
        except Exception:
            pass
    if font_attrs.get("bold") is not None:
        f.bold = font_attrs["bold"]
    if font_attrs.get("italic") is not None:
        f.italic = font_attrs["italic"]
    if font_attrs.get("color") is not None:
        try:
            f.color.rgb = font_attrs["color"]
        except Exception:
            pass


def _set_text_preserving(tf: TextFrame, text: str) -> None:
    """整体替换文本，保留首个 run 的字体样式，超长自动调小字号。"""
    font_attrs = _capture_font(tf)
    scale = 1.0
    longest = max((len(line) for line in text.split("\n")), default=0)
    if longest > _SHRINK_AT:
        scale = max(0.6, _SHRINK_AT / longest)

    tf.clear()
    lines = text.split("\n")
    for i, line in enumerate(lines):
        paragraph = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = paragraph.add_run()
        run.text = line
        _apply_font(run, font_attrs, scale)


class PptxFiller:
    def fill_and_export_pptx(
        self, template_path: str | Path, output_path: str | Path,
        values: dict[str, str], schema: TemplateSchema | None = None,
    ) -> str:
        prs = Presentation(str(template_path))
        fields = (schema.fields if schema else None)
        if fields is None:
            from ascendforge.domain.template_schema import FIELD_SCHEMA
            fields = FIELD_SCHEMA

        for field in fields:
            text = values.get(field.key)
            if not text:
                continue
            if field.slide > len(prs.slides):
                continue
            slide = prs.slides[field.slide - 1]
            for shape in slide.shapes:
                if shape.name == field.shape and shape.has_text_frame:
                    _set_text_preserving(shape.text_frame, text)
                    break

        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(out))
        return str(out)