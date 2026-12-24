---
name: ascend-tiling-planner
description: 昇腾向量算子 Tiling 分块与 UB 预算规划器：按元素数、张量数、UB 可用容量、核数计算满足 32B 对齐与双缓冲约束的候选 tile、尾块补齐量与 UB 占用率。当设计 Ascend C 分块参数或检查双缓冲 UB 是否溢出时使用。
---

# 昇腾 Tiling 分块与 UB 预算规划 (ascend-tiling-planner)

为 Ascend C 向量算子做**静态容量与对齐约束**规划：在写 kernel 之前排除 UB 溢出、违反 32B 对齐的候选分块，并给出尾块补齐规模。它补充 `ascend-op-spec`（只管算子契约）和 `ascend-c-scaffold`（消费 tile 参数生成工程）之间的分块决策环节。

## 何时使用

- 已知算子形状与数据类型，需要确定 `tile` 初值、`buffers`（单/双缓冲）与多核分块规模
- 担心双缓冲下 `TQue` 占用超出 UB 容量（如 192KB）
- 需要预估尾块非对齐情况下的 `DataCopyPad` 补齐元素数

## 何时不要使用

- 矩阵乘（Cube 单元 tiling，不按向量 UB 模型计算）
- 希望工具直接给出真实 NPU 时延——本工具只做静态计算，不做任何虚假时延预测

## 输入

通过 `tiling.py` 命令行参数（或 Python 函数 `plan_tiling`）传入：

| 参数 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `--elements` | int（必填） | — | 张量元素总数 |
| `--dtype-bytes` | int | 4 | 单元素字节数：fp32=4，fp16/bf16=2 |
| `--tensors` | int | 3 | 同时驻留 UB 的输入+输出张量数 |
| `--ub-kb` | float | 192 | 可用 UB 预算（KB），按目标 SoC 实测可用量调整 |
| `--cores` | int | 40 | 参与调度的向量核数 |
| `--min-tile` / `--max-tile` | int | 64 / 4096 | 候选范围（须为 8 的倍数） |
| `--max-candidates` | int | 6 | 最多输出候选数 |

## 输出

JSON 结构：
- `best` / `candidates[]`：每个候选含 `tile`、`buffers`、`ub_usage_bytes`、`ub_usage_kb`、`ub_utilization`、`total_chunks`、`tail_elements`、`padded_tail_elements`、`waves_over_cores`、`tile_aligned_32b`
- `rejected[]`：被 UB 预算或对齐下限直接排除的配置与原因
- `notes[]`：测量边界说明（静态规划不等于实测性能）

校验失败时输出 `{"ok": false, "error": "..."}`，退出码为 `2`。

## 依赖

- Python ≥ 3.8（仅标准库 `math` / `argparse` / `json`，无需第三方包）

## 使用示例

```bash
python tiling.py --elements 1048576 --tensors 3 --ub-kb 192 --cores 40
```

输出片段（真实可复算）：

```json
{
  "best": {"tile": 2048, "buffers": 2, "ub_usage_kb": 48.0, "total_chunks": 512, "tail_elements": 0, "tile_aligned_32b": true}
}
```

非整除规模示例：

```bash
python tiling.py --elements 100000 --tensors 3 --ub-kb 192 --max-tile 4096 --max-candidates 2
```

候选会给出非零的 `tail_elements` 与按 8 元素补齐的 `padded_tail_elements`，供 kernel 中 `DataCopyPad` 与写回边界判断参考。

## 限制

- 只计算容量、对齐和分块波次，不替代上板计时；最终 tile 应在精度门禁通过后由实测中位数决定
- 不生成 kernel 源码（源码生成请配合 `ascend-c-scaffold`）
