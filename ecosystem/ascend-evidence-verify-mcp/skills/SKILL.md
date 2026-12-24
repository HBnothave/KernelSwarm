---
name: ascend-evidence-verify-mcp-guide
description: 算子交付证据 JSON 校验 MCP（ascend-evidence-verify-mcp）MCP 连接器使用说明，覆盖全部 4 个工具的用途、参数与边界。
---

# 算子交付证据 JSON 校验 MCP 使用指南

标准 stdio MCP 连接器，提供文本 SHA-256 摘要计算、精度报告必填字段与数值有限性校验、基准报告样本重算交叉核对、SHA256 清单格式与重复路径检查四个工具，帮助评审方独立核验 JSON 证据。

## 可用 MCP 工具

- **sha256_text**：Compute SHA-256 hex digest of UTF-8 text.
- **validate_precision_report**：Check required fields and finite numbers in precision JSON.
- **validate_benchmark_report**：Recompute timing stats from samples_ms and cross-check reported median_ms.
- **validate_sha256_list**：Validate a list of {path, sha256} manifest entries.

## 使用示例

典型对话示例：
- 核对这份精度报告 JSON 有没有缺必填字段
- 重算这份基准报告里的 samples_ms 看中位数是否造假

也可直接通过 stdio JSON-RPC 调用 `tools/call`；安装后在支持 MCP 的客户端加载 `mcp.json` 即可（`mcp.json` 已内嵌完整服务端脚本，开箱即用，无需手动 pip install 或配置 API Key）。

## 依赖与安全边界

- 纯 Python 3.9+ 标准库；服务端使用 `-I -u -c` 隔离模式启动。
- 不访问网络、不执行子进程、不修改用户文件；对数组长度、元素范围与非法输入做显式校验并返回 `isError: true`。
- 静态计算与统计核验不替代真实 CANN 编译与 NPU 硬件测试。
