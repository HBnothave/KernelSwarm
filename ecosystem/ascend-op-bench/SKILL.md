---
name: ascend-op-bench
description: 对 Add / ReLU / GELU 的 NumPy 候选按分块配置预热 3 次、采样 9 次取中位数比较；只对通过 FP64 精度门禁的候选计时，保留全部原始微秒样本。
---

# Ascend 算子候选基准 (ascend-op-bench)

在同一输入上比较若干分块配置的 CPU 候选：先过精度门禁，再预热 3 次、采样 9 次取中位数，输出基线→最佳与全部样本。

## 何时使用

- 已经有一个通过精度检查的 Add / ReLU / GELU 需求，想比较不同分块（256 / 1024 / 8192 / 整段）的耗时
- 需要可复核的基准报告：每个候选的样本都要保留，而不是只给一个数字

## 输入

规格 JSON（可由 `ascend-op-spec` 生成）：

```json
{"operator":"Add","shape":[8,1024],"dtype":"float32","elements":8192,"atol":1e-05,"rtol":1e-05,"seed":20261126}
```

## 输出

```json
{"source":"cpu_measured","warmup":3,"repeats":9,"baseline_us":39.4,"best_us":4.7,
 "speedup":8.3,"best_chunk":0,
 "candidates":[{"chunk":1024,"passed":true,"median_us":39.4,"samples_us":[...]}]}
```

## 用法

```bash
python bench.py --spec ../ascend-op-spec/examples/add_spec.json --budget 4
```

- `--budget`：候选数量（1–4），默认 4；候选来自 `[256, 1024, 8192, 0(整段向量化)]`
- 退出码 2：全部候选精度失败，拒绝给出性能结论

## 边界

- 精度门禁在计时之前执行，失败候选标记 `passed:false` 并不参与 best
- 这是 CPU NumPy 分块比较，**不代表昇腾 NPU 加速比**
- 计时含 Python 循环开销；口径为 `time.perf_counter_ns` 单次调用，中位数结论
