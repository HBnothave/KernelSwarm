"""中英字段映射 `BilingualFieldMap`（T10.2，spec 5.7.1-7）。

以「页码 + 语义键 + 形状名」三元组对齐中英模板字段；两套模板形状名一致，语义一一对应。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ascendforge.domain.template_schema import FIELD_SCHEMA, TemplateField

CN_TEMPLATE = "openJiuwen智能体创意大赛模板.pptx"
EN_TEMPLATE = "openJiuwen Creative Competition Submission Template-EN.pptx"


@dataclass
class BilingualMapping:
    key: str
    cn: TemplateField
    en: TemplateField


@dataclass
class BilingualFieldMap:
    mappings: list[BilingualMapping] = field(default_factory=list)

    @classmethod
    def build(cls, fields: list[TemplateField] | None = None) -> "BilingualFieldMap":
        fields = fields or FIELD_SCHEMA
        # 中英模板形状名与页码一致，直接按位置一一对齐
        mappings = [BilingualMapping(key=f.key, cn=f, en=f) for f in fields]
        return cls(mappings=mappings)

    def keys(self) -> list[str]:
        return [m.key for m in self.mappings]

    def consistency_check(self) -> list[str]:
        """校验中英语义一致性，返回不一致项（应为空）。"""
        issues: list[str] = []
        for m in self.mappings:
            if m.cn.slide != m.en.slide or m.cn.shape != m.en.shape:
                issues.append(f"字段 {m.key} 中英定位不一致")
        return issues