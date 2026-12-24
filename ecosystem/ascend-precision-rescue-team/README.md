# 精度异常联合攻坚团 (ascend-precision-rescue-team)

精度比对失败时不要只会调大容差。由精度负责人带领误差建模、边界用例设计与容差独立仲裁三位专家，定位到底是实现 bug 还是合理的数值误差累积。

## 文件组成

- `manifest.json`：专家团清单（`package_type: agent_group`，含 1 leader + 3 成员 + 1 协作技能）
- `agents/leader/AGENT.md` 与各成员 `persona.md`：角色人设与协作边界
- `skills/precision-forensics-rescue/SKILL.md`：团队共享协作技能
- `scripts/precision_rescue_eval.py`：团队共享定量核验脚本（纯标准库、可独立运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（脚本零第三方依赖），兼容 openJiuwen `agent_group` 专家团加载机制。

## 输入与输出

输入：自然语言任务背景与参数数据。输出：多专家分角色评审意见 + Leader 综合决议与下一步验证清单。

## 使用示例

在 openJiuwen 中导入专家团后直接使用 `quick_inputs` 中的问题对话；也可本地验证脚本：`python scripts/precision_rescue_eval.py`。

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

## 适用边界与诚实声明

团队专家输出为工程决策辅助，不替代目标硬件上的真实测试验收。
