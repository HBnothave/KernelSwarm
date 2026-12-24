# 算子基准计时证据核验 Skill

对算子候选的一组计时样本（毫秒）做统计与可发布性门禁：计算中位数、均值、P90、最小/最大值、变异系数 CV，检查样本量（建议 ≥9）、预热次数（建议 ≥3）、精度门禁是否先通过，并声明测量来源 scope。

## 文件组成

- `bench_check.py`：自包含 CLI 与可导入函数
- `SKILL.md`：Agent 技能说明、参数与边界文档

## 依赖

Python 3.9+ 标准库（无第三方依赖、无硬件依赖）。

## 输入与输出

输入：命令行参数（见 SKILL.md）。输出：stdout 单行/多行 JSON，退出码 0 为成功、2 为参数错误。

## 使用示例

```bash
python bench_check.py --samples 0.82,0.80,0.81,0.83,0.79,0.80,0.82,0.81,0.80 --scope npu
```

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

## 适用边界与诚实声明

工具只能对传入数字做统计算术与一致性规则核验，无法独立证明计时样本确实来自 NPU；`scope_note` 已明确标注这一点。计时方差大（CV>5%）或样本不足 9 个时给出告警。
