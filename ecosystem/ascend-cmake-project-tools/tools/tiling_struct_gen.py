"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard




class TilingStructGenTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="host_tiling_struct_gen", name="host_tiling_struct_gen", description='根据给定字段名与合法基础类型列表，生成包含 BEGIN_TILING_DATA_DEF/REGISTER_TILING_DATA_CLASS 注释骨架的结构体文本，返回字符串供开发者审阅复制（不写文件、不编译）。', input_params={"type": "object", "properties": {"struct_name": {"type": "string", "description": "结构体名称，合法 C++ 标识符，如 AddTiling"}, "fields": {"type": "array", "description": "字段列表，如 [{\"name\":\"tile\",\"type\":\"uint32_t\"}]"}}, "required": ["struct_name", "fields"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            name = str(args.get("struct_name", ""))
            if not re.fullmatch(r"[A-Za-z_]\w{0,63}", name):
                raise ValueError("struct_name must be a valid C++ identifier")
            flist = args.get("fields")
            if not isinstance(flist, list) or not flist or len(flist) > 64:
                raise ValueError("fields must be a list of 1..64 items")
            allowed_types = {"uint8_t": 1, "int8_t": 1, "uint16_t": 2, "int16_t": 2, "uint32_t": 4, "int32_t": 4, "float": 4, "uint64_t": 8, "int64_t": 8}
            lines = [f"struct {name} {{"] if isinstance(name, str) else []
            total = 0
            seen = set()
            for f in flist:
                if not isinstance(f, dict) or not re.fullmatch(r"[A-Za-z_]\w{0,63}", str(f.get("name", ""))):
                    raise ValueError("each field needs a valid C++ name")
                t = str(f.get("type", "uint32_t"))
                if t not in allowed_types:
                    raise ValueError(f"unsupported field type {t}; allowed: {sorted(allowed_types)}")
                if f["name"] in seen:
                    raise ValueError(f"duplicate field name {f['name']}")
                seen.add(f["name"])
                total += allowed_types[t]
                lines.append(f"    {t} {f['name']};")
            lines.append("};")
            code_text = "// Ascend C host/device shared tiling fields (unofficial simple struct illustration)\n" + "\n".join(lines) + "\n// Register with REGISTER_TILING_DATA_CLASS per your CANN version template.\n"
            out = {"struct_name": name, "field_count": len(flist), "estimated_pod_bytes": total, "cpp_text": code_text, "note": "Simple C struct text for review; use the exact TilingData macro convention of your CANN sample for final builds."}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

