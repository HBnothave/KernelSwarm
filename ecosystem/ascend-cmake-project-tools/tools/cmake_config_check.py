"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard




class CmakeConfigCheckTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="ascend_cmake_config_check", name="ascend_cmake_config_check", description='检查 CMakeLists.txt 文本是否声明最低版本、构建类型、SOC/芯片型号变量与算子库构建目标，指出常见漏配项；纯文本核对，不调用 cmake。', input_params={"type": "object", "properties": {"cmake_text": {"type": "string", "description": "CMakeLists.txt 文件文本内容"}}, "required": ["cmake_text"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            txt = str(args.get("cmake_text", ""))
            if not txt.strip():
                raise ValueError("cmake_text must not be empty")
            checks = [
                {"item": "cmake_minimum_required", "pass": "cmake_minimum_required" in txt, "hint": "添加 cmake_minimum_required(VERSION 3.16) 或更高"},
                {"item": "soc_target_declaration", "pass": ("SOC_VERSION" in txt or "soc_version" in txt or "ASCEND_COMPUTE_UNIT" in txt or "-DSOC_VERSION" in txt), "hint": "明确 SOC_VERSION（如 Ascend910B1 / Ascend910B3，以实际环境为准）"},
                {"item": "build_target", "pass": ("add_library" in txt or "ascendc_library" in txt or "add_executable" in txt), "hint": "声明 kernel 库或可执行目标"},
                {"item": "build_type", "pass": ("CMAKE_BUILD_TYPE" in txt or "--build" in txt), "hint": "明确 Debug/Release 构建类型，避免计时对比不一致"},
            ]
            missing = [c["item"] for c in checks if not c["pass"]]
            out = {"checks": checks, "missing": missing, "ready_skeleton": len(missing) == 0, "note": "Text checks only; compilation must be verified on a real Ascend CANN toolchain environment."}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

