# 数值精度取证分析专家 (ascend-precision-forensics-expert)

不止判断过不过容差，还分析违例下标在 8/16/32 元素周期上的分布集中度，辅助定位 Ascend C 尾块未对齐、搬运偏移或向量掩码错误的专家模板。

## 文件组成

- `manifest.json`：专家包清单（`package_type: agent_template`）
- `persona/ascend-precision-forensics-expert.md`：专家角色定位、方法论与输出规范
- `scripts/precision_analyze.py`：配套量化分析脚本（纯标准库、可直接运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（仅标准库），导入 openJiuwen 生态的 Agent 运行时即可加载 `manifest.json`；脚本可脱离平台单独用 `python` 运行。

## 输入与输出

输入：自然语言问题描述，或脚本 CLI 参数（JSON 数组/CSV 列表）。输出：带 `result` 或 `error` 的结构化 JSON 与专家分析报告。

## 使用示例

1. 在 openJiuwen 中导入本专家包（`manifest.json`）。
2. 对话中输入示例：『请用数值精度取证分析专家分析这组数据』。
3. 或直接命令行运行脚本验证计算结果：`python scripts/precision_analyze.py `。

本地实跑命令：`python scripts/scripts/precision_analyze.py `

实测输出（退出码 0，`ok: true`）：

```json
{
  "ok": true,
  "result": {
    "error_stats": {
      "count": 32,
      "pass": false,
      "atol": 0.001,
      "rtol": 0.001,
      "max_abs_error": 0.5,
      "mean_abs_error": 0.0625,
      "rmse": 0.176776695297,
      "p95_abs_error": 0.5,
      "max_rel_error": 0.5,
      "violation_count": 4,
      "violation_ratio": 0.125,
      "first_violation_indices": [
        3,
        11,
        19,
        27
      ],
      "max_error_index": 3
    },
    "violation_index_sample": [
      3,
      11,
      19,
      27
    ],
    "periodicity_analysis": {
      "mod_8": {
        "top_residues": [
          {
            "residue": 3,
            "count": 4
          }
        ],
        "top_share": 1.0
      },
      "mod_16": {
        "top_residues": [
          {
            "residue": 3,
            "count": 2
          },
          {
            "residue": 11,
            "count": 2
          }
        ],
        "top_share": 0.5
      },
      "mod_32": {
        "top_residues": [
          {
            "residue": 3,
            "count": 1
          },
          {
            "residue": 11,
            "count": 1
          },
          {
            "residue": 19,
            "count": 1
          }
        ],
        "top_share": 0.25
      }
    },
    "diagnosis_hint": "违例在下标周期 mod_8 上高度集中（最高占比 100%），强烈建议排查向量宽度掩码、32B 对齐偏移或尾块步长计算。"
  }
}
```

负向参数实测返回退出码 `2` 与 `{"ok": false, "error": ...}`。

## 适用边界与诚实声明

静态建模与统计辅助工具，所有上板性能与精度结论以真实 CANN/NPU 测试为准。
