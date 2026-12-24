---
name: numeric-tolerance-guide
description: 两个纯标准库数值分析 openJiuwen 工具：对参考数组与实测数组做混合容差精确核验与误差分布统计；根据误差分布给出带安全系数的容差初值建议。 包含 数组误差精确核验 与 容差初值建议器 两个 openJiuwen 工具的使用规范、参数与边界。
---

# 数值误差统计与容差建议工具 使用指南

两个纯标准库数值分析 openJiuwen 工具：对参考数组与实测数组做混合容差精确核验与误差分布统计；根据误差分布给出带安全系数的容差初值建议。

## 包含工具

1. **数组误差精确核验**（`array_error_stats_tool`）：输入等长 reference 与 actual 数值数组及 atol/rtol，返回 pass 布尔值、max_abs/RMSE/P95/max_rel 误差、违例数量与前 20 个违例下标，支持审核外部 NPU 输出数值。
2. **容差初值建议器**（`tolerance_recommend_tool`）：根据一组已观测相对误差幅度分布（P50/P95/P99）与数据类型（fp32/fp16/bf16）给出带安全系数的初始 rtol/atol 参考值，并提醒不得直接用于发布放行。

## 使用示例

本地在项目 `openJiuwen` `.venv` 环境真实实例化 `ArrayErrorStatsTool` 并调用 `await tool.invoke(inputs)`（同时验证了 `stream` 输出一致）实测结果：

输入参数：

```json
{"reference": [1.0, 2.0, 3.0], "actual": [1.0, 2.000001, 3.5]}
```

实测输出：

```json
{
  "success": true,
  "count": 3,
  "pass": false,
  "atol": 1e-05,
  "rtol": 0.0001,
  "max_abs_error": 0.5,
  "mean_abs_error": 0.166667,
  "rmse": 0.288675134595,
  "p95_abs_error": 0.5,
  "max_rel_error": 0.166666666667,
  "violation_count": 1,
  "violation_ratio": 0.33333333,
  "first_violation_indices": [
    2
  ],
  "max_error_index": 2
}
```

## 依赖

Python 3.9+，已安装 `openjiuwen` SDK（`openjiuwen.core.foundation.tool.Tool` 与 `ToolCard`）。工具内部计算仅使用 Python 标准库，不调用 shell、不访问网络、不需要 API Key。

## 边界

本插件提供静态算术、规则扫描或统计分析能力；所有返回结果都不替代真实 CANN 编译或 NPU 硬件测试报告。
