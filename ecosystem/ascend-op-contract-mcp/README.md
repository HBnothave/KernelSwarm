# 常见向量算子接口契约查询 MCP (ascend-op-contract-mcp)

标准 stdio MCP 连接器，内置 Add/Sub/Mul/Div/ReLU/GELU/Sigmoid/Tanh/Abs/Sqrt 十种常见向量算子的参考接口契约（元数、dtype、广播语义与数值边界注意事项），支持列表查询、单算子查询、需求一致性核对与两算子对比。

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

- GELU 和 ReLU 的参考接口契约有什么区别？
- 核对 sqrt 用 fp32 不带广播是否符合参考契约
- 列出内置的所有常见向量算子契约

## 适用边界与诚实声明

所有工具均为确定性本地计算与格式校验；结果不声明硬件实测认证。
