# 算子竞赛交付合规审查团 (ascend-competition-audit-team)

面向 Ascend C 算子赛事/复赛提交的交付合规审查专家团：核对源码、设计文档、精度报告、NPU 计时证据与复现说明是否齐全一致，提前自查缺失项。

## 文件组成

- `manifest.json`：专家团清单（`package_type: agent_group`，含 1 leader + 3 成员 + 1 协作技能）
- `agents/leader/AGENT.md` 与各成员 `persona.md`：角色人设与协作边界
- `skills/delivery-compliance-audit/SKILL.md`：团队共享协作技能
- `scripts/delivery_audit.py`：团队共享定量核验脚本（纯标准库、可独立运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（脚本零第三方依赖），兼容 openJiuwen `agent_group` 专家团加载机制。

## 输入与输出

输入：自然语言任务背景与参数数据。输出：多专家分角色评审意见 + Leader 综合决议与下一步验证清单。

## 使用示例

在 openJiuwen 中导入专家团后直接使用 `quick_inputs` 中的问题对话；也可本地验证脚本：`python scripts/delivery_audit.py`。

团队共享核验脚本本地实跑：`python scripts/scripts/delivery_audit.py `，真实输出：

```json
{
  "ok": true,
  "result": {
    "file_count": 6,
    "category_matches": {
      "kernel_source": [
        "op_kernel/add_kernel.asc"
      ],
      "host_tiling_source": [
        "op_host/add_tiling.cpp"
      ],
      "build_config": [
        "CMakeLists.txt"
      ],
      "readme_steps": [
        "README.md"
      ],
      "precision_report": [
        "docs/precision_report.md"
      ],
      "benchmark_evidence": [
        "docs/benchmark_report.md"
      ]
    },
    "missing_categories": [],
    "benchmark_cross_check": {
      "recomputed_publishable": true,
      "median_matches": true,
      "recomputed_median": 0.8
    },
    "submission_ready_static": true
  }
}
```

（专家团对话决策由宿主模型按各成员 `persona.md`/`AGENT.md` 协同生成；此处展示包内共享核验脚本的真实运行输出。）

## 适用边界与诚实声明

团队专家输出为工程决策辅助，不替代目标硬件上的真实测试验收。
