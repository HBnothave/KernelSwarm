"""产物可视化 `ArtifactView`（T9.2，spec 5.6.1-3）。

以文本化视图呈现工程目录 / 验证结论 / 性能对比 / 调优报告，输入-过程-输出均可视。
"""

from __future__ import annotations

from pathlib import Path

from ascendforge.models.performance import TuningReport
from ascendforge.models.project import OperatorProject


class ArtifactView:
    def render(self, project: OperatorProject, tuning: TuningReport | None = None) -> str:
        lines = [f"# 产物视图：{project.name} (v{project.version})"]
        lines += ["", "## 1. 工程目录"]
        root = Path(project.root_dir)
        if root.exists():
            for p in sorted(root.rglob("*")):
                if p.is_file():
                    lines.append(f"  - {p.relative_to(root)}")
        else:
            lines.append("  - （工程目录不存在）")

        lines += ["", "## 2. 编译结论"]
        comp = project.latest_compile()
        lines.append(f"  - 状态: {comp.status.value if comp else 'N/A'}")
        if comp and comp.artifacts:
            lines.append(f"  - 产物: {', '.join(comp.artifacts)}")

        lines += ["", "## 3. 精度验证"]
        prec = project.latest_precision()
        if prec:
            lines.append(f"  - 通过: {prec.passed}, {prec.detail}")
        else:
            lines.append("  - N/A")

        lines += ["", "## 4. 性能与调优"]
        if tuning:
            lines.append(f"  - 负载类型: {tuning.workload_kind}")
            lines.append(f"  - 基线/最优: {tuning.baseline_total_us}us / {tuning.best_total_us}us")
            lines.append(f"  - 提升: {tuning.improvement_pct:.1f}% (瓶颈: {tuning.bottleneck.value})")
            lines.append(f"  - 复现命令: {'; '.join(tuning.reproducible_cmds)}")
        else:
            lines.append("  - N/A")
        return "\n".join(lines) + "\n"