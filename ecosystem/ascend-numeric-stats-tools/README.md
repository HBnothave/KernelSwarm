# 数值误差统计与容差建议工具 (ascend-numeric-stats-tools)

两个纯标准库数值分析 openJiuwen 工具：对参考数组与实测数组做混合容差精确核验与误差分布统计；根据误差分布给出带安全系数的容差初值建议。

## 文件组成

- `tools/array_error_stats.py`：自包含 openJiuwen `Tool` 子类 `ArrayErrorStatsTool`（同时实现 `invoke` 与 `stream`）
- `tools/tolerance_recommend.py`：自包含 openJiuwen `Tool` 子类 `ToleranceRecommendTool`（同时实现 `invoke` 与 `stream`）
- `skills/numeric-tolerance-guide/SKILL.md`：使用指南
- `avatars/avatar.png`：图标
- `manifest.json`：插件清单

## 依赖

Python 3.9+，`openjiuwen` Python SDK（继承 `Tool`/`ToolCard`）；无网络与命令行执行依赖。

## 输入与输出

输入：各工具的 JSON Schema 定义参数（见 `manifest.json` 与 SKILL.md）。输出：统一 `{"success": bool, ...}` 字典。

## 使用示例

安装依赖后在 openJiuwen 中加载插件 `manifest.json` 即可直接调用两个工具；例如调用 `数组误差精确核验`，参数：`{"reference": [1.0, 2.0, 3.0], "actual": [1.0, 2.000001, 3.5]}`。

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

## 适用边界与诚实声明

纯本地确定性计算/静态文本规则，输出不包含硬件上板实测数据承诺。
