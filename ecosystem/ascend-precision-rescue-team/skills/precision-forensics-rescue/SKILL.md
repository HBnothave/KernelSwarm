---
name: precision-forensics-rescue
description: 精度异常联合攻坚团专用协作技能：精度比对失败时不要只会调大容差。由精度负责人带领误差建模、边界用例设计与容差独立仲裁三位专家，定位到底是实现 bug 还是合理的数值误差累积。
---

# precision-forensics-rescue

## 何时使用

当用户的问题属于以下领域时使用本技能：精度比对失败时不要只会调大容差。由精度负责人带领误差建模、边界用例设计与容差独立仲裁三位专家，定位到底是实现 bug 还是合理的数值误差累积。

## 协作分工

- **精度攻关负责人**（leader）：协调误差定位实验，裁定是修改代码实现还是申请有依据的容差调整
- **数值误差建模师**（`numerical_error_modeler`）：分析 FP16/BF16 舍入、累加顺序、溢出与特殊函数近似带来的理论误差
- **边界用例设计师**（`boundary_case_designer`）：构造非对齐、极小/极大数值、特殊符号与退化形状的最小复现用例
- **容差独立仲裁员**（`tolerance_arbiter`）：独立审核容差调整申请是否有理论依据，防止用放宽容差掩盖代码缺陷

## 共享核验脚本

包根目录 `scripts/precision_rescue_eval.py` 为纯 Python 标准库 CLI，团队任意成员可运行它获取确定性计算结果：

```bash
python scripts/precision_rescue_eval.py 
```

团队共享核验脚本本地实跑：`python scripts/scripts/precision_rescue_eval.py `，真实输出：

```json
{
  "ok": true,
  "result": {
    "stats": {
      "count": 16,
      "pass": true,
      "atol": 0.001,
      "rtol": 0.001,
      "max_abs_error": 0.0001,
      "mean_abs_error": 5e-05,
      "rmse": 7.0710678e-05,
      "p95_abs_error": 0.0001,
      "max_rel_error": 0.0001,
      "violation_count": 0,
      "violation_ratio": 0.0,
      "first_violation_indices": [],
      "max_error_index": 1
    },
    "top_mod32_residue_share": 0.0,
    "dtype_machine_epsilon_approx": 1.19e-07,
    "max_rel_to_epsilon": 840.34,
    "decision": "accept_implementation_for_this_sample"
  }
}
```

（专家团对话决策由宿主模型按各成员 `persona.md`/`AGENT.md` 协同生成；此处展示包内共享核验脚本的真实运行输出。）

## 交付规范

- 每个结论标注证据来源（用户输入 / 脚本复算 / 经验假设）。
- 不执行 shell 拼接注入，不在未经用户授权时修改工程源码。
- 最终交付包含明确的负责人与最小验证动作。
