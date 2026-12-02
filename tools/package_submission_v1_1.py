"""Build an allowlisted, reproducible contest submission directory and ZIP."""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables/v1.1"
PACKAGE = OUT / "KernelSwarm_复赛提交材料"
PACKAGE.mkdir(exist_ok=True)
DEMO = PACKAGE / "01_DEMO"


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def tree(src, dest):
    for p in src.rglob("*"):
        if p.is_file() and not any(part in ("__pycache__", ".pytest_cache", "workspace") for part in p.relative_to(src).parts) and not p.name.endswith((".pyc", ".pyo")):
            copy(p, dest / p.relative_to(src))


def publish_files():
    return [p for p in sorted(PACKAGE.rglob("*")) if p.is_file() and
            not any(x in ("__pycache__", ".pytest_cache", "workspace", ".venv") for x in p.relative_to(PACKAGE).parts) and
            not p.name.endswith((".pyc", ".pyo"))]


def main():
    for folder in ["01_DEMO", "02_演示视频", "03_答辩PPT", "04_技术报告", "05_实测证据"]:
        (PACKAGE / folder).mkdir(exist_ok=True)
    tree(ROOT / "src/kernelswarm", DEMO / "src/kernelswarm")
    tree(ROOT / "tests/kernelswarm", DEMO / "tests")
    for name in ["requirements-demo.txt", "requirements-sdk.txt", "requirements-dev-demo.txt", "启动演示.bat", "安装并启动openJiuwen版.bat", "start_demo.sh"]:
        copy(ROOT / name, DEMO / name)
    for name in ["launch_demo.py", "check_sdk.py", "refresh_repositories.py"]:
        copy(ROOT / "tools" / name, DEMO / "tools" / name)
    tree(ROOT / "evidence/npu", DEMO / "evidence/npu")
    (DEMO / "evidence/validation").mkdir(exist_ok=True)
    (DEMO / "pyproject.toml").write_text('''[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "kernelswarm-demo"
version = "1.1.0"
description = "KernelSwarm evidence driven operator workflow"
requires-python = ">=3.11,<3.14"
dependencies = ["numpy>=1.24,<3"]

[project.optional-dependencies]
sdk = ["openjiuwen==0.1.21"]
dev = ["pytest>=8,<10"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
kernelswarm = ["web/*.html", "web/*.css", "web/*.js", "data/*.json"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
''', "utf-8")
    guide = (OUT / "运行与复现指南.md").read_text("utf-8")
    portable = """## Windows 免安装体验

进入 `Windows免安装版`，双击 `KernelSwarm.exe`，无需安装 Python 或联网。
保持同目录的 `_internal` 与 `evidence` 文件夹完整。默认自动打开本地浏览器。
此版使用明确标注的 builtin 编排，CPU 数值验证与候选采样均实际执行。
实际 openJiuwen 编排请使用下方源码版启动方式，安装 SDK 0.1.21。

"""
    guide = guide.replace("## 先体验本地 DEMO", portable + "## 先体验本地 DEMO")
    (DEMO / "README.md").write_text(guide, "utf-8")
    copy(OUT / "运行与复现指南.md", PACKAGE / "04_技术报告/运行与复现指南.md")

    # Distribute exact source files whose hashes are attached to both measured reports.
    tree(ROOT / "evidence/npu_source", DEMO / "npu_project")
    tree(ROOT / "evidence/npu_source_v2", DEMO / "npu_project_v2")
    tree(ROOT / "evidence/npu_source_v2", DEMO / "evidence/npu_source_v2")
    tree(ROOT / "evidence/repositories", DEMO / "evidence/repositories")
    (DEMO / "npu_project/README.md").write_text("""# KernelSwarm 910B 实测原始工程

本目录四个源文件是 2026-11-26 上板实测的原始字节，SHA-256 与证据 JSON 完全一致。
Linux aarch64 / Ascend 910B4 / CANN 9.2.1 / Python 3.11 / NumPy / CMake。
加载当前 CANN 安装的 set_env.sh，确认 ASCEND_HOME_PATH 后执行：

```bash
python run_npu.py --operator Add --elements 1048576
python run_npu.py --operator ReLU --elements 1048576
```

每次生成 npu-evidence.json，请分别保存避免覆盖结果。
默认逻辑设备 0。基线是 tile=1024 / 8 核 / 单缓冲的本项目实现。
tile=256 单核的慢速候选保留在原始数据中，不用于报告加速比。
失败会保存编译与执行记录并返回非零状态；全部候选与边界回归通过才返回成功。
性能结论限于所用形状与实现，不代表相对官方算子库的收益。
""", "utf-8")
    # Frozen local mode is intentionally small; the optional SDK remains in the source edition.
    tree(ROOT / ".build/portable-dist-v3/KernelSwarm", DEMO / "Windows免安装版")
    tree(ROOT / "src/kernelswarm/web", DEMO / "Windows免安装版/_internal/kernelswarm/web")
    tree(ROOT / "evidence/npu", DEMO / "Windows免安装版/evidence/npu")
    (DEMO / "Windows免安装版/说明.txt").write_text("双击 KernelSwarm.exe。无需 Python 或联网。请保留同目录 _internal 与 evidence。\n该版为 builtin 编排，实际 openJiuwen 请用上级源码版 SDK 启动器。\n关闭终端或 Ctrl+C 停止本地服务。\n", "utf-8-sig")
    licenses = DEMO / "第三方许可"
    licenses.mkdir(exist_ok=True)
    copy(ROOT / ".build/oj-sdk/openjiuwen-0.1.21.dist-info/LICENSE", licenses / "openJiuwen-Apache-2.0.txt")
    copy(Path("D:/anaconda/LICENSE_PYTHON.txt"), licenses / "Python-LICENSE.txt")
    for dirname, target in [("numpy-2.5.5.dist-info", "NumPy"), ("pyinstaller-6.22.3.dist-info", "PyInstaller")]:
        tree(ROOT / ".build/portable-venv/Lib/site-packages" / dirname / "licenses", licenses / target)
    (licenses / "NOTICE.md").write_text("# 第三方说明\n\n本项目自行实现工作台、任务状态、数值验证与工程生成。使用 openJiuwen 公共工作流 API，SDK 按其 Apache-2.0 许可提供。\nWindows 免安装版包含 Python 与 NumPy，使用 PyInstaller 打包；相关许可随附。第三方组件及其依赖保留各自许可。\n初赛资料与本次自采实验数据属于参赛项目上下文，未在本包中附带个人账号、登录态或 API 密钥。\n", "utf-8")

    for name in ["KernelSwarm_3分钟演示.mp4", "KernelSwarm_演示字幕.srt", "KernelSwarm_演示讲解稿.md"]:
        copy(OUT / name, PACKAGE / "02_演示视频" / name)
    copy(OUT / "KernelSwarm_复赛答辩.pptx", PACKAGE / "03_答辩PPT/KernelSwarm_复赛答辩.pptx")
    for name in ["KernelSwarm_技术报告.pdf", "KernelSwarm_技术报告.md"]:
        copy(OUT / name, PACKAGE / "04_技术报告" / name)
    tree(ROOT / "evidence/npu", PACKAGE / "05_实测证据/npu")
    tree(ROOT / "evidence/npu_source", PACKAGE / "05_实测证据/npu_source")
    tree(ROOT / "evidence/npu_source_v2", PACKAGE / "05_实测证据/npu_source_v2")
    tree(ROOT / "evidence/repositories", PACKAGE / "05_实测证据/repositories")
    tree(ROOT / "evidence/validation", PACKAGE / "05_实测证据/validation")
    copy(ROOT / ".build/sdk-check.log", PACKAGE / "05_实测证据/validation/openjiuwen_sdk.log")
    copy(ROOT / ".build/tests-v1.1.log", PACKAGE / "05_实测证据/validation/工作区完整测试.log")
    copy(ROOT / ".build/tests-package-v1.1.log", PACKAGE / "05_实测证据/validation/独立提交包测试.log")
    copy(OUT / "提交包验收记录.json", PACKAGE / "05_实测证据/validation/提交包验收记录.json")
    copy(ROOT / ".build/video-duration-v1.1.json", PACKAGE / "05_实测证据/validation/video_encoding.json")

    readme = """# 算子蜂群 KernelSwarm · 复赛提交材料

天空属于哈夫卡队 / Coding / 2026-11-26

## 快速体验

Windows：解压本包，进入 `01_DEMO/Windows免安装版`，双击 `KernelSwarm.exe`。
无需安装 Python 或联网。它执行真实 CPU 数值校验与候选搜索，使用 builtin 编排。
实际 openJiuwen 模式：进入 `01_DEMO`，运行“安装并启动openJiuwen版.bat”。
Linux / macOS：进入 `01_DEMO`，执行 `bash start_demo.sh`，需 Python 3.11–3.13。

## 本轮增强

CANN 仓库检索：8 个真实仓库，24,734 条路径，按平台过滤，固定 commit 与 blob 摘要。
每个新任务自动导出 repository_references.json，引用仍需人工核对兼容性。
NPU 证据支持导入、内部一致性检查、设备筛选与同条件比较门禁。
最新复现使用 npu_project_v2，旧 npu_project 和两份 v1 结果仅作历史留档。

## 四项材料

|要求|位置|
|---|---|
|可运行 DEMO|01_DEMO：免安装版、源码版与独立 NPU 工程|
|小于三分钟的视频|02_演示视频：小于 3 分钟中文讲解视频、字幕、脚本|
|答辩 PPT|03_答辩PPT：13 页可编辑 PPTX，包含讲解备注|
|技术报告/项目文档|04_技术报告：13 页 PDF、Markdown 与复现指南|

05_实测证据保留两种设备上两种 NPU 算子的原始日志、采样与对应源文件，以及 SDK 调用和测试记录。
文件校验清单见 manifest.json。独立产品测试 43 项，工作区完整回归 89 项。

## 已验证结果与能力范围

本地：Add、ReLU、GELU tanh 近似 FP32，规格检查、确认、精度门禁、候选实测、恢复与下载。
NPU：910B4 / CANN 9.2.1 与 Ascend910_9362 / CANN 9.3.0，Add 和 ReLU 真实编译运行，各 30 组不同规模边界回归通过。
910B v2：Add 34.030 → 6.170 µs，ReLU 32.683 → 6.303 µs。
A3 v2：Add 33.724 → 7.372 µs，ReLU 32.450 → 7.103 µs。两边软件环境不同，不提供芯片间加速比。
性能相对本项目 tile=1024、8 核、单缓冲配置，采用 ACL 设备事件计时，不代表优于官方库。
网页创建任务为 CPU 执行，NPU 页是已采集证据。本版本没有自动 Notebook 调度。
源码版真实使用 openJiuwen 0.1.21 Workflow API；角色为领域规则与工具组件，未集成外部 LLM、WorkSwarm 或 A2A。

本包按官网核对的 ZIP、≤500MB 和四项材料要求制作。仅生成材料，尚未上传官网。
"""
    (PACKAGE / "00_请先阅读.md").write_text(readme, "utf-8")
    files = []
    for p in publish_files():
        if p.is_file() and p.name != "manifest.json":
            files.append({"path": p.relative_to(PACKAGE).as_posix(), "bytes": p.stat().st_size,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    (PACKAGE / "manifest.json").write_text(json.dumps({"schema": "kernelswarm-submission-v1", "files": files}, ensure_ascii=False, indent=2), "utf-8")
    target = OUT / "openJiuwen创新大赛创意作品_天空属于哈夫卡队.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in publish_files():
            if p.is_file():
                z.write(p, p.relative_to(PACKAGE))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        manifest = json.loads(z.read("manifest.json"))
        for f in manifest["files"]:
            assert hashlib.sha256(z.read(f["path"])).hexdigest() == f["sha256"]
    assert target.stat().st_size < 500_000_000
    print(json.dumps({"zip": str(target), "bytes": target.stat().st_size, "files": len(files), "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "manifest_verified": True}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
