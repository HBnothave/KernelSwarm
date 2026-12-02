"""算子工程生成（T5.3–T5.4，spec 5.2.1-2）。

调用 msopgen 生成含算子原型定义、算子信息配置的工程目录；未确认（confirmed=False）
时拒绝执行（spec 5.2.1-5/6）。
"""

from __future__ import annotations

from pathlib import Path

from ascendforge.domain.kernel_generator import (
    generate_host,
    generate_kernel,
    generate_operator_json,
)
from ascendforge.gateway.cann_tool_gateway import CannToolGateway
from ascendforge.models.operator import OperatorSpec, TargetSpec, TilingPlan
from ascendforge.models.project import OperatorProject


class ProjectGenerator:
    def __init__(self, gateway: CannToolGateway | None = None) -> None:
        self.gateway = gateway

    def generate_operator_project(
        self, spec: OperatorSpec, target: TargetSpec, workspace_root: str,
        tiling: TilingPlan | None = None,
    ) -> OperatorProject:
        if not spec.confirmed:
            raise PermissionError("算子规格未确认，禁止生成工程（spec 5.2.1-5/6）")

        op_dir = Path(workspace_root) / spec.name
        (op_dir / "op_host").mkdir(parents=True, exist_ok=True)
        (op_dir / "op_kernel").mkdir(parents=True, exist_ok=True)

        # 调用 msopgen 生成工程骨架（dry_run 下回放）
        if self.gateway is not None:
            self.gateway.invoke_cann_tool("msopgen", ["-t", spec.name, "-s", target.soc])

        (op_dir / "op_kernel" / f"{spec.name.lower()}.cpp").write_text(
            generate_kernel(spec, tiling) if tiling else f"// kernel for {spec.name}\n",
            encoding="utf-8",
        )
        (op_dir / "op_host" / f"{spec.name.lower()}_host.cpp").write_text(
            generate_host(spec, tiling) if tiling else f"// host for {spec.name}\n",
            encoding="utf-8",
        )
        (op_dir / f"{spec.name}.json").write_text(generate_operator_json(spec), encoding="utf-8")

        return OperatorProject(
            name=spec.name, spec=spec, target=target, tiling=tiling, root_dir=str(op_dir),
        )

    def list_artifacts(self, project: OperatorProject) -> list[str]:
        root = Path(project.root_dir)
        if not root.exists():
            return []
        return [str(p.relative_to(root)) for p in sorted(root.rglob("*")) if p.is_file()]