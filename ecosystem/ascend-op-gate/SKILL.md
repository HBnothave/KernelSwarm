---
name: ascend-op-gate
description: 在比较性能前，用 FP64 参考和边界用例验证一个 NumPy 算子候选是否满足 FP32 精度门禁。适用于 Add / ReLU / GELU 等逐元素算子，输出机器可读的通过/失败报告。
---

# Ascend Operator Gate

一个独立、可复用的精度门禁 Skill。它不依赖 openJiuwen SDK，也不依赖昇腾硬件；用于在 CPU 侧先判断候选“算得对不对”，再决定是否值得进入性能比较。

## 何时使用

- 写完一个 Add / ReLU / GELU 候选，想在基准测试前验证数值正确性。
- 想把“精度不通过就不比较性能”的规则接入自己的工作流。
- 需要一个可审计的 JSON 报告，记录用例、误差、候选源码摘要和环境。

## 输入

规格文件（JSON）：

```json
{
  "operator": "add",
  "shape": [8, 1024],
  "dtype": "float32",
  "atol": 1e-5,
  "rtol": 1e-5,
  "seed": 20261126
}
```

候选文件（Python）：必须定义 `run(inputs: dict) -> numpy.ndarray`，其中 `inputs` 的键为 `x`（Add 还有 `y`），值为 FP32 `numpy.ndarray`。

## 输出

一个 JSON 报告，包含：

- `pass`：是否全部用例通过。
- `cases`：每个边界规模的通过情况。
- `failures`：失败用例、位置与误差。
- `max_abs_error`、`max_rel_error`。
- `candidate_sha256`：候选源码摘要。
- `environment`：Python、NumPy、平台。

退出码：`0` 通过，`1` 失败，`2` 输入错误。

## 使用

```bash
python op_gate.py --spec examples/add_spec.json --candidate examples/candidate_add.py --out report.json
```

运行测试：

```bash
python -m pytest tests -q
```

## 边界用例

除规格形状外，会覆盖 1、7、8、15、16、31、32、33、127、255、256、257、1023、1024、1025 等非对齐与尾块规模；输入包含零、负数与固定种子随机值。GELU 使用 tanh 近似定义。

## 限制

- 只验证数值正确性，不做性能测量，不替代 NPU 实机验证。
- 不穷尽 IEEE-754 极端输入（NaN、Inf、次正规数）。
- 候选文件在本机执行，调用方应只运行可信代码。
