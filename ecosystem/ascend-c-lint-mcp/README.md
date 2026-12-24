# Ascend C 源码静态规则扫描 MCP (ascend-c-lint-mcp)

标准 stdio MCP 连接器，提供 Ascend C 源码规则体检、队列 EnQue/DeQue 配对计数、规则目录查询与非整除尾块风险预估四个工具。纯本地文本分析，不编译不执行任何代码。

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

- 扫描这段 Ascend C 代码里有没有未对齐 DataCopy
- 检查队列 inQueue 的 EnQue 和 DeQue 次数是否一致
- 内置了哪些 Ascend C 静态检查规则？

## 适用边界与诚实声明

所有工具均为确定性本地计算与格式校验；结果不声明硬件实测认证。
