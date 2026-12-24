---
name: ascend-tolerance-advisor
version: 1.0.0
description: 根据两组数值数组（参考值 vs 实测/候选值）按混合容差 |a-r| <= atol + rtol*|r| 逐点核验，给出最大/平均/RMSE/P95 误差、违例下标与前 20 个违例位置；也可基于一组相对误差分布建议带安全系数的 rtol/atol 初值。
---

# 数值误差分析与容差建议 Skill (ascend-tolerance-advisor)

根据两组数值数组（参考值 vs 实测/候选值）按混合容差 |a-r| <= atol + rtol*|r| 逐点核验，给出最大/平均/RMSE/P95 误差、违例下标与前 20 个违例位置；也可基于一组相对误差分布建议带安全系数的 rtol/atol 初值。

本 Skill 附带一个**零第三方依赖、纯 Python 标准库**的可执行命令行脚本 `tolerance_advisor.py`，所有输出均为结构化 JSON，便于直接接入 KernelSwarm 蜂群的规格、开发、验证与交付节点。

## 何时使用

- 设计或评审 Ascend C 向量算子时，需要客观数值/静态规则辅助判断，而不是凭感觉下结论。
- 需要一份可复算、可粘贴到评审记录里的 JSON 证据片段。

## 依赖

Python 3.9+（仅标准库 `argparse` / `json` / `math` / `re`），无需安装第三方包，无需昇腾硬件。

## 运行命令

```bash
python tolerance_advisor.py --mode check --reference [1.0,2.0,3.0,-4.0] --actual [1.0,2.0,3.2,-4.0]
```

## 输入输出

`check` 模式输入 `--reference` 与 `--actual` 两个等长 JSON 数值数组（长度 1–100000，必须全为有限数），输出逐元素混合容差判定结果与违例索引列表。`suggest` 模式输入 `--rel-errors`（观测到的相对误差幅度 JSON 数组）与 `--dtype`（fp32/fp16/bf16），输出 P50/P95/P99 与带安全系数的初始容差建议。

## 输出字段

所有正常调用返回 `{"ok": true, "result": ...}`（退出码 0）；参数不合法时返回 `{"ok": false, "error": "..."}` 并以退出码 2 退出。

## 适用边界

数组级误差核验是精确的，但 `suggest` 给出的容差只是基于已观测误差的工程初值（乘了安全系数），不能直接当作交付放行标准；放行容差仍须由算子契约与全量边界用例共同确定。

实际命令：

```bash
python tolerance_advisor.py --mode check --reference [1.0,2.0,3.0,-4.0] --actual [1.0,2.0,3.2,-4.0]
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "count": 4,
    "pass": false,
    "atol": 1e-05,
    "rtol": 0.0001,
    "max_abs_error": 0.2,
    "mean_abs_error": 0.05,
    "rmse": 0.1,
    "p95_abs_error": 0.2,
    "max_rel_error": 0.066666666667,
    "violation_count": 1,
    "violation_ratio": 0.25,
    "first_violation_indices": [
      2
    ],
    "max_error_index": 2
  }
}
```
