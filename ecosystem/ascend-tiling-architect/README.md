# 昇腾 Tiling 规划架构师 (ascend-tiling-architect)

面向 Ascend C 向量算子 Tiling 规划的专家模板：综合 UB 容量预算、32B 对齐、多核块数分配与尾块占比评估候选 tile，给出可复算的工程排序建议。

## 文件组成

- `manifest.json`：专家包清单（`package_type: agent_template`）
- `persona/ascend-tiling-architect.md`：专家角色定位、方法论与输出规范
- `scripts/tiling_advisor.py`：配套量化分析脚本（纯标准库、可直接运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（仅标准库），导入 openJiuwen 生态的 Agent 运行时即可加载 `manifest.json`；脚本可脱离平台单独用 `python` 运行。

## 输入与输出

输入：自然语言问题描述，或脚本 CLI 参数（JSON 数组/CSV 列表）。输出：带 `result` 或 `error` 的结构化 JSON 与专家分析报告。

## 使用示例

1. 在 openJiuwen 中导入本专家包（`manifest.json`）。
2. 对话中输入示例：『请用昇腾 Tiling 规划架构师分析这组数据』。
3. 或直接命令行运行脚本验证计算结果：`python scripts/tiling_advisor.py --candidates 256,512,1024,2048,4096,8192 --total-elements 1048573`。

本地实跑命令：`python scripts/scripts/tiling_advisor.py --candidates 256,512,1024,2048,4096,8192 --total-elements 1048573`

实测输出（退出码 0，`ok: true`）：

```json
{
  "ok": true,
  "result": {
    "total_elements": 1048573,
    "candidates": [
      {
        "tile_elements": 256,
        "ub_fits": true,
        "ub_usage_ratio": 0.03125,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 4096,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 253,
          "tail_ratio": 0.9883
        },
        "score": 149.688
      },
      {
        "tile_elements": 512,
        "ub_fits": true,
        "ub_usage_ratio": 0.0625,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 2048,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 509,
          "tail_ratio": 0.9941
        },
        "score": 149.375
      },
      {
        "tile_elements": 1024,
        "ub_fits": true,
        "ub_usage_ratio": 0.125,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 1024,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 1021,
          "tail_ratio": 0.9971
        },
        "score": 148.75
      },
      {
        "tile_elements": 2048,
        "ub_fits": true,
        "ub_usage_ratio": 0.25,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 512,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 2045,
          "tail_ratio": 0.9985
        },
        "score": 143.123
      },
      {
        "tile_elements": 4096,
        "ub_fits": true,
        "ub_usage_ratio": 0.5,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 256,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 4093,
          "tail_ratio": 0.9993
        },
        "score": 127.81
      },
      {
        "tile_elements": 8192,
        "ub_fits": true,
        "ub_usage_ratio": 1.0,
        "aligned_to_32B": true,
        "core_plan": {
          "total_chunks": 128,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 8189,
          "tail_ratio": 0.9996
        },
        "score": 116.406
      }
    ],
    "recommended_tile": 256,
    "feasible_count": 6,
    "warnings": [
      "Static UB model only; verify real TPipe/TQue buffer count and CANN API constraints on target SOC."
    ]
  }
}
```

负向参数实测返回退出码 `2` 与 `{"ok": false, "error": ...}`。

## 适用边界与诚实声明

静态建模与统计辅助工具，所有上板性能与精度结论以真实 CANN/NPU 测试为准。
