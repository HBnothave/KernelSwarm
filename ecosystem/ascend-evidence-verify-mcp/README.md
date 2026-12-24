# 算子交付证据 JSON 校验 MCP (ascend-evidence-verify-mcp)

标准 stdio MCP 连接器，提供文本 SHA-256 摘要计算、精度报告必填字段与数值有限性校验、基准报告样本重算交叉核对、SHA256 清单格式与重复路径检查四个工具，帮助评审方独立核验 JSON 证据。

## 文件组成

- `manifest.json`：MCP 连接器包描述（`package_type: mcp`）
- `mcp.json`：stdio MCP 启动配置（内嵌 `server.py` 完整源码，开箱即用）
- `server.py`：独立 stdio NDJSON JSON-RPC 服务端源码
- `skills/SKILL.md`：工具说明与调用指南
- `icon.png`：图标

## 依赖

Python 3.9+ 标准库；无需第三方包、无需 API Key。

## 输入与输出

协议：stdio NDJSON（`initialize` / `ping` / `tools/list` / `tools/call`）。输出：标准 MCP `content` 文本 JSON 或 `isError: true` 错误对象。

## 使用示例

在支持 MCP 的 Agent 客户端中配置/加载本连接器的 `mcp.json` 后直接对话调用：

- 核对这份精度报告 JSON 有没有缺必填字段
- 重算这份基准报告里的 samples_ms 看中位数是否造假
- 校验这组 sha256 清单格式和重复路径

## 适用边界与诚实声明

所有工具均为确定性本地计算与格式校验；结果不声明硬件实测认证。
