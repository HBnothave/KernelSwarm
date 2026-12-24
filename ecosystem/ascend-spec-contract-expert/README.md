# 算子接口契约与测试矩阵专家 (ascend-spec-contract-expert)

为常见向量算子制定接口契约、检查 dtype/广播约束并生成覆盖非对齐边界、极值和特殊值的测试形状矩阵的专家模板。

## 文件组成

- `manifest.json`：专家包清单（`package_type: agent_template`）
- `persona/ascend-spec-contract-expert.md`：专家角色定位、方法论与输出规范
- `scripts/spec_builder.py`：配套量化分析脚本（纯标准库、可直接运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（仅标准库），导入 openJiuwen 生态的 Agent 运行时即可加载 `manifest.json`；脚本可脱离平台单独用 `python` 运行。

## 输入与输出

输入：自然语言问题描述，或脚本 CLI 参数（JSON 数组/CSV 列表）。输出：带 `result` 或 `error` 的结构化 JSON 与专家分析报告。

## 使用示例

1. 在 openJiuwen 中导入本专家包（`manifest.json`）。
2. 对话中输入示例：『请用算子接口契约与测试矩阵专家分析这组数据』。
3. 或直接命令行运行脚本验证计算结果：`python scripts/spec_builder.py --op div --dtype fp32`。

本地实跑命令：`python scripts/scripts/spec_builder.py --op div --dtype fp32`

实测输出（退出码 0，`ok: true`）：

```json
{
  "ok": true,
  "result": {
    "contract_check": {
      "operator": "Div",
      "contract_consistent": true,
      "reasons": [
        "Div test generator must exclude divisor near zero unless zero-division policy is explicitly specified."
      ],
      "contract": {
        "op": "Div",
        "arity": 2,
        "dtypes": [
          "fp32",
          "fp16"
        ],
        "supports_broadcast": true,
        "notes": [
          "除数接近 0 时误差放大；精度测试需显式排除或单独标注零除策略"
        ],
        "ref_hint": "CANN elementwise div",
        "key": "div"
      }
    },
    "test_shapes": {
      "1d": [
        [
          1
        ],
        [
          7
        ],
        [
          8
        ],
        [
          9
        ],
        [
          15
        ],
        [
          16
        ],
        [
          31
        ],
        [
          32
        ],
        [
          33
        ],
        [
          63
        ],
        [
          64
        ],
        [
          65
        ],
        [
          255
        ],
        [
          256
        ],
        [
          257
        ],
        [
          1023
        ],
        [
          1024
        ],
        [
          1025
        ],
        [
          4095
        ],
        [
          4096
        ],
        [
          8191
        ]
      ],
      "2d": [
        [
          1,
          1
        ],
        [
          1,
          7
        ],
        [
          1,
          8
        ],
        [
          1,
          9
        ],
        [
          1,
          15
        ],
        [
          1,
          16
        ],
        [
          1,
          31
        ],
        [
          1,
          32
        ],
        [
          1,
          33
        ],
        [
          1,
          63
        ],
        [
          1,
          64
        ],
        [
          1,
          65
        ],
        [
          4,
          255
        ],
        [
          4,
          257
        ],
        [
          16,
          1023
        ]
      ]
    },
    "special_values": {
      "values": [
        1.0,
        -1.0,
        1e-30,
        1e+30,
        0.0
      ],
      "warning": "denominator zero policy must be explicitly defined (inf/nan vs throw)"
    },
    "dtype_coverage_note": "Always validate all declared dtypes against FP64 reference on target board."
  }
}
```

负向参数实测返回退出码 `2` 与 `{"ok": false, "error": ...}`。

## 适用边界与诚实声明

静态建模与统计辅助工具，所有上板性能与精度结论以真实 CANN/NPU 测试为准。
