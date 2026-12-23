---
name: ascend-npu-evidence-audit
description: 校验昇腾 NPU 实测证据 JSON 的内部一致性（计时协议、编译返回码、边界回归、固定输入摘要、中位数一致），并拒绝在软件栈不同的两份记录之间直接比较。
---

# NPU 实测证据一致性校验 (ascend-npu-evidence-audit)

在引用一份上板数据之前先检查它是否自洽：schema、算子与形状、计时协议、编译与回归记录、候选样本与中位数、源码 SHA-256。跨 CANN / 编译器环境的比较会被拒绝。

## 何时使用

- 收到一份 `kernelswarm-npu-v1/v2` 证据 JSON，想确认它内部自洽
- 想比较两次上板记录，但需要先确认软件栈、源码、输入摘要是否一致

## 输入

证据 JSON（由 `ascend-c-scaffold` 生成的工程运行 `run_npu.py` 产出）。

## 输出

```json
{"valid": true, "errors": [], "device": {"family": "910B", "model": "..."},
 "trust": "检查记录内部一致性；哈希与日志不构成设备可信认证，提交前应复现"}
```

`--compare` 输出 `{"comparable": true/false, "reasons": [...], "rows": [...]}`。

## 用法

```bash
python audit.py ../examples/Add_910B_v2.json
python audit.py a.json --compare b.json
```

## 检查内容

- schema 与 `source=npu_measured`；operator ∈ {Add, ReLU}；dtype=float32
- measurement：timer=aclrtEventElapsedTime、warmup=5、samples=9、launches_per_sample=20
- build 至少 2 条且 returncode=0；cases 覆盖（v2 要求 ≥30 个不同规模）
- 候选：通过者须有 9 个正数样本，中位数与 median_us 一致；best/baseline/speedup 自洽
- sources 里四个源文件的 SHA-256 必须齐全（v2）
- v2 还要求固定输入摘要一致、候选 soc_name 与环境一致

## 限制

- 只做「记录内部一致性」检查，**不等于设备可信认证**
- 不验证硬件本身、不替你重跑；结论仍以实际复现为准
- v1 与 v2 之间、跨 CANN 版本的记录不可直接比较（`--compare` 会返回不可比及原因）
