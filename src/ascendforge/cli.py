"""AscendForge 命令行入口。

用法：
  python -m ascendforge demo            # 跑最短演示路径并产出全部交付物
  python -m ascendforge run --goal "实现一个 Add 算子，输入 [8,1024] fp16"
  python -m ascendforge evidence        # 生成演示资产与佐证包
  python -m ascendforge materials       # 一键产出全部交付物
"""

from __future__ import annotations

import argparse

from ascendforge.config.settings import load_settings
from ascendforge.domain.material_forge import MaterialForge
from ascendforge.interaction.artifact_view import ArtifactView
from ascendforge.models.task import NodeStatus
from ascendforge.orchestration.orchestrator_agent import OrchestratorAgent


def _run(goal: str, workspace: str, materials: str, templates: str) -> int:
    settings = load_settings()
    agent = OrchestratorAgent(settings=settings, workspace_root=workspace,
                              materials_dir=materials, templates_dir=templates)
    record = agent.run_operator_pipeline(goal, confirm=True)
    for stage in record.stages:
        mark = "OK " if stage.status == NodeStatus.DONE else stage.status.value
        print(f"[{mark}] {stage.name}")
    project = agent.last_project
    if project is not None:
        print(ArtifactView().render(project, agent.last_tuning_report))
    print(f"交付物目录：{materials}")
    return 0 if record.status_of("report") == NodeStatus.DONE else 1


def _evidence(materials: str, templates: str) -> int:
    """T17.3 生成演示资产与佐证包。"""
    forge = MaterialForge(templates_dir=templates)
    files = forge.generate_submission_materials(materials_dir=materials, include_v2=True)
    for f in files:
        print("GEN:", f)
    return 0


def _materials(materials: str, templates: str) -> int:
    """T17.3 一键产出全部交付物（不跑闭环）。"""
    forge = MaterialForge(templates_dir=templates)
    files = forge.generate_submission_materials(materials_dir=materials, include_v2=True)
    for f in files:
        print("GEN:", f)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ascendforge")
    sub = parser.add_subparsers(dest="cmd")

    p_demo = sub.add_parser("demo", help="跑最短演示路径并产出全部交付物")
    p_demo.add_argument("--workspace", default="workspace")
    p_demo.add_argument("--materials", default="materials")
    p_demo.add_argument("--templates", default=".")

    p_run = sub.add_parser("run", help="运行指定算子需求")
    p_run.add_argument("--goal", default="实现一个 Add 算子，输入 [8,1024] fp16")
    p_run.add_argument("--workspace", default="workspace")
    p_run.add_argument("--materials", default="materials")
    p_run.add_argument("--templates", default=".")

    p_ev = sub.add_parser("evidence", help="生成演示资产与佐证包")
    p_ev.add_argument("--materials", default="materials")
    p_ev.add_argument("--templates", default=".")

    p_mat = sub.add_parser("materials", help="一键产出全部交付物")
    p_mat.add_argument("--materials", default="materials")
    p_mat.add_argument("--templates", default=".")

    args = parser.parse_args(argv)
    if args.cmd == "run":
        return _run(args.goal, args.workspace, args.materials, args.templates)
    if args.cmd == "evidence":
        return _evidence(args.materials, args.templates)
    if args.cmd == "materials":
        return _materials(args.materials, args.templates)
    # 默认 demo
    goal = "实现一个 Add 算子，输入 [8,1024] fp16"
    return _run(goal, "workspace", "materials", ".")


if __name__ == "__main__":
    raise SystemExit(main())