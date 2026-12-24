# 算子立项与需求契约评审团 (ascend-op-charter-team)

在写一行 Ascend C 代码之前，由立项负责人统筹需求拆解、精度契约与交付怀疑派评审，把模糊的‘做一个高性能算子’变成边界清晰、可验收的算子规格书。

## 文件组成

- `manifest.json`：专家团清单（`package_type: agent_group`，含 1 leader + 3 成员 + 1 协作技能）
- `agents/leader/AGENT.md` 与各成员 `persona.md`：角色人设与协作边界
- `skills/op-charter-review/SKILL.md`：团队共享协作技能
- `scripts/charter_check.py`：团队共享定量核验脚本（纯标准库、可独立运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（脚本零第三方依赖），兼容 openJiuwen `agent_group` 专家团加载机制。

## 输入与输出

输入：自然语言任务背景与参数数据。输出：多专家分角色评审意见 + Leader 综合决议与下一步验证清单。

## 使用示例

在 openJiuwen 中导入专家团后直接使用 `quick_inputs` 中的问题对话；也可本地验证脚本：`python scripts/charter_check.py`。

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

## 适用边界与诚实声明

团队专家输出为工程决策辅助，不替代目标硬件上的真实测试验收。
