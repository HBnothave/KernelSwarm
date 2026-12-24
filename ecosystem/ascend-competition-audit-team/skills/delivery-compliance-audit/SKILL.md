---
name: delivery-compliance-audit
description: 算子竞赛交付合规审查团专用协作技能：面向 Ascend C 算子赛事/复赛提交的交付合规审查专家团：核对源码、设计文档、精度报告、NPU 计时证据与复现说明是否齐全一致，提前自查缺失项。
---

# delivery-compliance-audit

## 何时使用

当用户的问题属于以下领域时使用本技能：面向 Ascend C 算子赛事/复赛提交的交付合规审查专家团：核对源码、设计文档、精度报告、NPU 计时证据与复现说明是否齐全一致，提前自查缺失项。

## 协作分工

- **交付审查负责人**（leader）：汇总完整性、真实性与可复现性三方核查结果，输出阻塞提交项与非阻塞优化项清单
- **交付物完整性审计员**（`artifact_completeness_auditor`）：对照赛事材料要求逐项核对目录与文件是否缺失
- **证据真实性审计员**（`evidence_authenticity_auditor`）：交叉核对报告中的中位数与原始样本、SHA256 与精度标志是否自洽
- **可复现性审查员**（`reproducibility_reviewer`）：检查第三方能否根据 README、依赖说明和环境版本复跑交付

## 共享核验脚本

包根目录 `scripts/delivery_audit.py` 为纯 Python 标准库 CLI，团队任意成员可运行它获取确定性计算结果：

```bash
python scripts/delivery_audit.py 
```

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

## 交付规范

- 每个结论标注证据来源（用户输入 / 脚本复算 / 经验假设）。
- 不执行 shell 拼接注入，不在未经用户授权时修改工程源码。
- 最终交付包含明确的负责人与最小验证动作。
