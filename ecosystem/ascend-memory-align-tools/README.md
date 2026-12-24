# 昇腾片上内存与对齐计算工具 (ascend-memory-align-tools)

两个专注片上内存规划的 openJiuwen 工具：多缓冲 UB 容量预算计算与 DataCopyPad 32B 对齐/尾块参数推算，来自 KernelSwarm Tiling 规划环节。

## 文件组成

- `tools/ub_budget_tool.py`：自包含 openJiuwen `Tool` 子类 `UbBudgetTool`（同时实现 `invoke` 与 `stream`）
- `tools/data_copy_align.py`：自包含 openJiuwen `Tool` 子类 `DataCopyAlignTool`（同时实现 `invoke` 与 `stream`）
- `skills/memory-align-guide/SKILL.md`：使用指南
- `avatars/avatar.png`：图标
- `manifest.json`：插件清单

## 依赖

Python 3.9+，`openjiuwen` Python SDK（继承 `Tool`/`ToolCard`）；无网络与命令行执行依赖。

## 输入与输出

输入：各工具的 JSON Schema 定义参数（见 `manifest.json` 与 SKILL.md）。输出：统一 `{"success": bool, ...}` 字典。

## 使用示例

安装依赖后在 openJiuwen 中加载插件 `manifest.json` 即可直接调用两个工具；例如调用 `UB 容量预算计算`，参数：`{"tile_elements": 4096, "dtype_bytes": 4, "tensor_count": 3, "ub_kb": 192, "buffers": 2}`。

本地在项目 `openJiuwen` `.venv` 环境真实实例化 `UbBudgetTool` 并调用 `await tool.invoke(inputs)`（同时验证了 `stream` 输出一致）实测结果：

输入参数：

```json
{"tile_elements": 4096, "dtype_bytes": 4, "tensor_count": 3, "ub_kb": 192, "buffers": 2}
```

实测输出：

```json
{
  "success": true,
  "budget": {
    "tile_elements": 4096,
    "dtype_bytes": 4,
    "tensor_count": 3,
    "buffers": 2,
    "align_bytes": 32,
    "per_tensor_raw_bytes": 32768,
    "per_tensor_aligned_bytes": 32768,
    "total_ub_bytes": 98304,
    "ub_limit_bytes": 196608,
    "ub_limit_kb": 192.0,
    "usage_ratio": 0.5,
    "fits": true,
    "margin_bytes": 98304,
    "suggested_tile_max_under_ub": 8192,
    "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
  }
}
```

## 适用边界与诚实声明

纯本地确定性计算/静态文本规则，输出不包含硬件上板实测数据承诺。
