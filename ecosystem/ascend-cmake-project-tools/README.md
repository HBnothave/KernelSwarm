# Ascend C 工程配置与 Tiling 结构生成工具 (ascend-cmake-project-tools)

两个面向 Ascend C 工程骨架的工具：静态核对 CMakeLists 构建配置要点（不执行编译）；按字段列表生成 host 侧 TilingData 结构体与 BEGIN_TILING_DATA_DEF 宏骨架文本。

## 文件组成

- `tools/cmake_config_check.py`：自包含 openJiuwen `Tool` 子类 `CmakeConfigCheckTool`（同时实现 `invoke` 与 `stream`）
- `tools/tiling_struct_gen.py`：自包含 openJiuwen `Tool` 子类 `TilingStructGenTool`（同时实现 `invoke` 与 `stream`）
- `skills/project-config-guide/SKILL.md`：使用指南
- `avatars/avatar.png`：图标
- `manifest.json`：插件清单

## 依赖

Python 3.9+，`openjiuwen` Python SDK（继承 `Tool`/`ToolCard`）；无网络与命令行执行依赖。

## 输入与输出

输入：各工具的 JSON Schema 定义参数（见 `manifest.json` 与 SKILL.md）。输出：统一 `{"success": bool, ...}` 字典。

## 使用示例

安装依赖后在 openJiuwen 中加载插件 `manifest.json` 即可直接调用两个工具；例如调用 `CMakeLists 配置核对`，参数：`{"cmake_text": "cmake_minimum_required(VERSION 3.16)\nproject(op)\nset(SOC_VERSION Ascend910B1)\nadd_library(kernels SHARED kernel.asc)"}`。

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

## 适用边界与诚实声明

纯本地确定性计算/静态文本规则，输出不包含硬件上板实测数据承诺。
