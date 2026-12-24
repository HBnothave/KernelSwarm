---
name: project-config-guide
description: 两个面向 Ascend C 工程骨架的工具：静态核对 CMakeLists 构建配置要点（不执行编译）；按字段列表生成 host 侧 TilingData 结构体与 BEGIN_TILING_DATA_DEF 宏骨架文本。 包含 CMakeLists 配置核对 与 TilingData 结构体骨架生成 两个 openJiuwen 工具的使用规范、参数与边界。
---

# Ascend C 工程配置与 Tiling 结构生成工具 使用指南

两个面向 Ascend C 工程骨架的工具：静态核对 CMakeLists 构建配置要点（不执行编译）；按字段列表生成 host 侧 TilingData 结构体与 BEGIN_TILING_DATA_DEF 宏骨架文本。

## 包含工具

1. **CMakeLists 配置核对**（`ascend_cmake_config_check`）：检查 CMakeLists.txt 文本是否声明最低版本、构建类型、SOC/芯片型号变量与算子库构建目标，指出常见漏配项；纯文本核对，不调用 cmake。
2. **TilingData 结构体骨架生成**（`host_tiling_struct_gen`）：根据给定字段名与合法基础类型列表，生成包含 BEGIN_TILING_DATA_DEF/REGISTER_TILING_DATA_CLASS 注释骨架的结构体文本，返回字符串供开发者审阅复制（不写文件、不编译）。

## 使用示例

本地在项目 `openJiuwen` `.venv` 环境真实实例化 `CmakeConfigCheckTool` 并调用 `await tool.invoke(inputs)`（同时验证了 `stream` 输出一致）实测结果：

输入参数：

```json
{"cmake_text": "cmake_minimum_required(VERSION 3.16)\nproject(op)\nset(SOC_VERSION Ascend910B1)\nadd_library(kernels SHARED kernel.asc)"}
```

实测输出：

```json
{
  "success": true,
  "checks": [
    {
      "item": "cmake_minimum_required",
      "pass": true,
      "hint": "添加 cmake_minimum_required(VERSION 3.16) 或更高"
    },
    {
      "item": "soc_target_declaration",
      "pass": true,
      "hint": "明确 SOC_VERSION（如 Ascend910B1 / Ascend910B3，以实际环境为准）"
    },
    {
      "item": "build_target",
      "pass": true,
      "hint": "声明 kernel 库或可执行目标"
    },
    {
      "item": "build_type",
      "pass": false,
      "hint": "明确 Debug/Release 构建类型，避免计时对比不一致"
    }
  ],
  "missing": [
    "build_type"
  ],
  "ready_skeleton": false,
  "note": "Text checks only; compilation must be verified on a real Ascend CANN toolchain environment."
}
```

## 依赖

Python 3.9+，已安装 `openjiuwen` SDK（`openjiuwen.core.foundation.tool.Tool` 与 `ToolCard`）。工具内部计算仅使用 Python 标准库，不调用 shell、不访问网络、不需要 API Key。

## 边界

本插件提供静态算术、规则扫描或统计分析能力；所有返回结果都不替代真实 CANN 编译或 NPU 硬件测试报告。
