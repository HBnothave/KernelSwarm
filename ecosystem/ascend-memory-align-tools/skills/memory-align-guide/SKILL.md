---
name: memory-align-guide
description: 两个专注片上内存规划的 openJiuwen 工具：多缓冲 UB 容量预算计算与 DataCopyPad 32B 对齐/尾块参数推算，来自 KernelSwarm Tiling 规划环节。 包含 UB 容量预算计算 与 DataCopyPad 对齐参数推算 两个 openJiuwen 工具的使用规范、参数与边界。
---

# 昇腾片上内存与对齐计算工具 使用指南

两个专注片上内存规划的 openJiuwen 工具：多缓冲 UB 容量预算计算与 DataCopyPad 32B 对齐/尾块参数推算，来自 KernelSwarm Tiling 规划环节。

## 包含工具

1. **UB 容量预算计算**（`ub_budget_calc`）：输入 tile 元素数、数据类型字节数、驻留张量缓冲份数、UB 可用 KB 与缓冲倍数，计算 32B 对齐后总占用、占用率、余量与 UB 容量上限内最大 tile。仅做静态容量算术。
2. **DataCopyPad 对齐参数推算**（`data_copy_align_calc`）：根据搬运元素数、dtype 字节数和 32B 对齐要求计算对齐元素数、补齐元素数、DataCopyPad burst/block 参数提示与对齐风险说明。

## 使用示例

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

## 依赖

Python 3.9+，已安装 `openjiuwen` SDK（`openjiuwen.core.foundation.tool.Tool` 与 `ToolCard`）。工具内部计算仅使用 Python 标准库，不调用 shell、不访问网络、不需要 API Key。

## 边界

本插件提供静态算术、规则扫描或统计分析能力；所有返回结果都不替代真实 CANN 编译或 NPU 硬件测试报告。
