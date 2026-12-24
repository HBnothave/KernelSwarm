---
name: ascend-bench-evidence-check
version: 1.0.0
description: 对算子候选的一组计时样本（毫秒）做统计与可发布性门禁：计算中位数、均值、P90、最小/最大值、变异系数 CV，检查样本量（建议 ≥9）、预热次数（建议 ≥3）、精度门禁是否先通过，并声明测量来源 scope。
---

# 算子基准计时证据核验 Skill (ascend-bench-evidence-check)

对算子候选的一组计时样本（毫秒）做统计与可发布性门禁：计算中位数、均值、P90、最小/最大值、变异系数 CV，检查样本量（建议 ≥9）、预热次数（建议 ≥3）、精度门禁是否先通过，并声明测量来源 scope。

本 Skill 附带一个**零第三方依赖、纯 Python 标准库**的可执行命令行脚本 `bench_check.py`，所有输出均为结构化 JSON，便于直接接入 KernelSwarm 蜂群的规格、开发、验证与交付节点。

## 何时使用

- 设计或评审 Ascend C 向量算子时，需要客观数值/静态规则辅助判断，而不是凭感觉下结论。
- 需要一份可复算、可粘贴到评审记录里的 JSON 证据片段。

## 依赖

Python 3.9+（仅标准库 `argparse` / `json` / `math` / `re`），无需安装第三方包，无需昇腾硬件。

## 运行命令

```bash
python bench_check.py --samples 0.82,0.80,0.81,0.83,0.79,0.80,0.82,0.81,0.80 --scope npu
```

## 输入说明

`--samples` 为逗号分隔的正浮点计时样本（单位 ms，至少 3 个，上限 10000 个）；`--precision-passed` 指明该候选是否已通过精度门禁（未通过时 `publishable` 必为 false 并告警）；`--scope` 声明样本来自 `npu` 还是 `cpu`，工具原样写入结果防止把 CPU 微基准误当 NPU 实测。

## 输出字段

所有正常调用返回 `{"ok": true, "result": ...}`（退出码 0）；参数不合法时返回 `{"ok": false, "error": "..."}` 并以退出码 2 退出。

## 适用边界

工具只能对传入数字做统计算术与一致性规则核验，无法独立证明计时样本确实来自 NPU；`scope_note` 已明确标注这一点。计时方差大（CV>5%）或样本不足 9 个时给出告警。

实际命令：

```bash
python bench_check.py --samples 0.82,0.80,0.81,0.83,0.79,0.80,0.82,0.81,0.80 --scope npu
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "count": 9,
    "median_ms": 0.81,
    "mean_ms": 0.808889,
    "min_ms": 0.79,
    "max_ms": 0.83,
    "p90_ms": 0.83,
    "cv": 0.015692,
    "precision_passed": true,
    "warmup": 3,
    "scope": "npu",
    "publishable": true,
    "warnings": [],
    "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
  }
}
```
