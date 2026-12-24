---
name: op-charter-review
description: 算子立项与需求契约评审团专用协作技能：在写一行 Ascend C 代码之前，由立项负责人统筹需求拆解、精度契约与交付怀疑派评审，把模糊的‘做一个高性能算子’变成边界清晰、可验收的算子规格书。
---

# op-charter-review

## 何时使用

当用户的问题属于以下领域时使用本技能：在写一行 Ascend C 代码之前，由立项负责人统筹需求拆解、精度契约与交付怀疑派评审，把模糊的‘做一个高性能算子’变成边界清晰、可验收的算子规格书。

## 协作分工

- **算子立项负责人**（leader）：统筹算子目标、约束边界与验收口径，汇总三方意见形成可执行的 Charter 决议
- **需求拆解分析师**（`requirement_analyst`）：把算子名称、形状域、广播语义、数据类型与目标芯片拆解成显式需求条目
- **精度契约制定师**（`precision_contractor`）：为算子定义参考基准、混合容差 atol/rtol 与特殊值（NaN/Inf/除零）处理策略
- **交付证据怀疑派评审**（`delivery_skeptic`）：专门挑战无法复现、口径模糊、缺乏证据支撑的性能或精度承诺

## 共享核验脚本

包根目录 `scripts/charter_check.py` 为纯 Python 标准库 CLI，团队任意成员可运行它获取确定性计算结果：

```bash
python scripts/charter_check.py 
```

团队共享核验脚本本地实跑：`python scripts/scripts/charter_check.py `，真实输出：

```json
{
  "ok": true,
  "result": {
    "complete_required_fields": true,
    "missing_fields": [],
    "policy_issues": [],
    "ready_to_start_coding": true,
    "required_field_template": [
      "operator_name",
      "input_count",
      "dtypes",
      "target_soc",
      "tolerance_atol",
      "tolerance_rtol",
      "benchmark_scope",
      "special_value_policy"
    ]
  }
}
```

（专家团对话决策由宿主模型按各成员 `persona.md`/`AGENT.md` 协同生成；此处展示包内共享核验脚本的真实运行输出。）

## 交付规范

- 每个结论标注证据来源（用户输入 / 脚本复算 / 经验假设）。
- 不执行 shell 拼接注入，不在未经用户授权时修改工程源码。
- 最终交付包含明确的负责人与最小验证动作。
