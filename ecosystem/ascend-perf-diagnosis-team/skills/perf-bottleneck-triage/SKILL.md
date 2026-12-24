---
name: perf-bottleneck-triage
description: 算子性能瓶颈联合诊断团专用协作技能：当算子跑通了但不够快时，由性能诊断主持人组织流水同步分析、访存搬运审计与测量方法复核，避免凭直觉乱调 Tiling 或拿 CPU/NPU 混测时间吹牛。
---

# perf-bottleneck-triage

## 何时使用

当用户的问题属于以下领域时使用本技能：当算子跑通了但不够快时，由性能诊断主持人组织流水同步分析、访存搬运审计与测量方法复核，避免凭直觉乱调 Tiling 或拿 CPU/NPU 混测时间吹牛。

## 协作分工

- **性能诊断主持人**（leader）：收敛三方假设并排序最可能的瓶颈根因，给出按优先级排列的验证实验清单
- **流水并行分析师**（`pipeline_flow_analyst`）：分析 MTE2/Vector/MTE3 流水重叠、队列深度与同步等待开销
- **访存搬运审计师**（`memory_movement_auditor`）：审查 GM↔UB 搬运次数、对齐效率、重复读写的冗余搬运
- **测量方法审计师**（`measurement_auditor`）：审计计时口径（NPU event/CPU wall time）、预热次数、样本量与方差

## 共享核验脚本

包根目录 `scripts/perf_evidence_eval.py` 为纯 Python 标准库 CLI，团队任意成员可运行它获取确定性计算结果：

```bash
python scripts/perf_evidence_eval.py 
```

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

## 交付规范

- 每个结论标注证据来源（用户输入 / 脚本复算 / 经验假设）。
- 不执行 shell 拼接注入，不在未经用户授权时修改工程源码。
- 最终交付包含明确的负责人与最小验证动作。
