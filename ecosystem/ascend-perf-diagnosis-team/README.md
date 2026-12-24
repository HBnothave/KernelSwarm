# 算子性能瓶颈联合诊断团 (ascend-perf-diagnosis-team)

当算子跑通了但不够快时，由性能诊断主持人组织流水同步分析、访存搬运审计与测量方法复核，避免凭直觉乱调 Tiling 或拿 CPU/NPU 混测时间吹牛。

## 文件组成

- `manifest.json`：专家团清单（`package_type: agent_group`，含 1 leader + 3 成员 + 1 协作技能）
- `agents/leader/AGENT.md` 与各成员 `persona.md`：角色人设与协作边界
- `skills/perf-bottleneck-triage/SKILL.md`：团队共享协作技能
- `scripts/perf_evidence_eval.py`：团队共享定量核验脚本（纯标准库、可独立运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（脚本零第三方依赖），兼容 openJiuwen `agent_group` 专家团加载机制。

## 输入与输出

输入：自然语言任务背景与参数数据。输出：多专家分角色评审意见 + Leader 综合决议与下一步验证清单。

## 使用示例

在 openJiuwen 中导入专家团后直接使用 `quick_inputs` 中的问题对话；也可本地验证脚本：`python scripts/perf_evidence_eval.py`。

团队共享核验脚本本地实跑：`python scripts/scripts/perf_evidence_eval.py `，真实输出：

```json
{
  "ok": true,
  "result": {
    "candidate": {
      "count": 10,
      "median_ms": 0.8,
      "mean_ms": 0.804,
      "min_ms": 0.79,
      "max_ms": 0.82,
      "p90_ms": 0.82,
      "cv": 0.01337,
      "precision_passed": true,
      "warmup": 3,
      "scope": "npu",
      "publishable": true,
      "warnings": [],
      "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
    },
    "baseline": {
      "count": 10,
      "median_ms": 1.25,
      "mean_ms": 1.251,
      "min_ms": 1.24,
      "max_ms": 1.27,
      "p90_ms": 1.26,
      "cv": 0.007949,
      "precision_passed": true,
      "warmup": 3,
      "scope": "npu",
      "publishable": true,
      "warnings": [],
      "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
    },
    "speedup_ratio": 1.5625,
    "same_scope": true,
    "evidence_usable": true,
    "caveats": []
  }
}
```

（专家团对话决策由宿主模型按各成员 `persona.md`/`AGENT.md` 协同生成；此处展示包内共享核验脚本的真实运行输出。）

## 适用边界与诚实声明

团队专家输出为工程决策辅助，不替代目标硬件上的真实测试验收。
