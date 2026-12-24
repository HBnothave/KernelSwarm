# 数值误差分析与容差建议 Skill

根据两组数值数组（参考值 vs 实测/候选值）按混合容差 |a-r| <= atol + rtol*|r| 逐点核验，给出最大/平均/RMSE/P95 误差、违例下标与前 20 个违例位置；也可基于一组相对误差分布建议带安全系数的 rtol/atol 初值。

## 文件组成

- `tolerance_advisor.py`：自包含 CLI 与可导入函数
- `SKILL.md`：Agent 技能说明、参数与边界文档

## 依赖

Python 3.9+ 标准库（无第三方依赖、无硬件依赖）。

## 输入与输出

输入：命令行参数（见 SKILL.md）。输出：stdout 单行/多行 JSON，退出码 0 为成功、2 为参数错误。

## 使用示例

```bash
python tolerance_advisor.py --mode check --reference [1.0,2.0,3.0,-4.0] --actual [1.0,2.0,3.2,-4.0]
```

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

## 适用边界与诚实声明

数组级误差核验是精确的，但 `suggest` 给出的容差只是基于已观测误差的工程初值（乘了安全系数），不能直接当作交付放行标准；放行容差仍须由算子契约与全量边界用例共同确定。
