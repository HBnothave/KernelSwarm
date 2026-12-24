# 算子性能证据分析专家 (ascend-perf-evidence-analyst)

分析算子计时样本的中位数、波动率 CV、离群点与单调漂移趋势，拦截样本量不足、scope 不明或未过精度门禁的基准测试声明的专家模板。

## 文件组成

- `manifest.json`：专家包清单（`package_type: agent_template`）
- `persona/ascend-perf-evidence-analyst.md`：专家角色定位、方法论与输出规范
- `scripts/bench_analyze.py`：配套量化分析脚本（纯标准库、可直接运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（仅标准库），导入 openJiuwen 生态的 Agent 运行时即可加载 `manifest.json`；脚本可脱离平台单独用 `python` 运行。

## 输入与输出

输入：自然语言问题描述，或脚本 CLI 参数（JSON 数组/CSV 列表）。输出：带 `result` 或 `error` 的结构化 JSON 与专家分析报告。

## 使用示例

1. 在 openJiuwen 中导入本专家包（`manifest.json`）。
2. 对话中输入示例：『请用算子性能证据分析专家分析这组数据』。
3. 或直接命令行运行脚本验证计算结果：`python scripts/bench_analyze.py `。

本地实跑命令：`python scripts/scripts/bench_analyze.py `

实测输出（退出码 0，`ok: true`）：

```json
{
  "ok": true,
  "result": {
    "stats": {
      "count": 12,
      "median_ms": 0.805,
      "mean_ms": 0.806667,
      "min_ms": 0.79,
      "max_ms": 0.83,
      "p90_ms": 0.82,
      "cv": 0.015259,
      "precision_passed": true,
      "warmup": 3,
      "scope": "npu",
      "publishable": true,
      "warnings": [],
      "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
    },
    "outlier_samples": [],
    "outlier_count": 0,
    "first_half_vs_last_half_drift_ratio": 0.0251,
    "suspected_thermal_or_throttling": false,
    "speedup_vs_baseline": 1.4907,
    "interpretation": "Publishable evidence"
  }
}
```

负向参数实测返回退出码 `2` 与 `{"ok": false, "error": ...}`。

## 适用边界与诚实声明

静态建模与统计辅助工具，所有上板性能与精度结论以真实 CANN/NPU 测试为准。
