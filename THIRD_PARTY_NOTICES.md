# 第三方组件与许可

本项目自行实现工作台、任务状态、数值验证、工程生成与证据导入。使用的第三方组件如下：

| 组件 | 版本 / 范围 | 许可 | 用途 |
|---|---|---|---|
| openJiuwen | 0.1.21（可选） | Apache-2.0 | Workflow 编排 |
| NumPy | requirements.txt 锁定 | BSD-3-Clause | CPU 数值计算 |
| Lucide Static | 1.81.0（内联 SVG） | ISC | 界面图标 |
| PyInstaller | 仅用于 Windows 免安装版构建 | GPL-2.0 with exception | 打包 Python 运行时 |
| Python | 3.11–3.13 | PSF License | 运行时 |

- openJiuwen 许可全文：https://github.com/openJiuwen-ai/agent-core/blob/develop/LICENSE
- Lucide 许可全文：`src/kernelswarm/web/vendor/lucide/LICENSE`
- NumPy 许可：https://numpy.org/doc/stable/license.html

本仓库不包含 CANN SDK 二进制或商业软件代码。NPU 证据目录只保存本项目自采的原始 JSON、编译日志与对应源文件摘要；CANN 头文件与编译器由使用者按华为许可自行安装。

Windows 免安装版如随 Release 分发，另附 PyInstaller 与 Python 的许可文本；提交包本身不包含该二进制。
