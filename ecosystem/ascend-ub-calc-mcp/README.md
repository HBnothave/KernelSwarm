# 昇腾 UB 与对齐参数计算 MCP (ascend-ub-calc-mcp)

标准 stdio MCP 连接器，提供 UB 多缓冲容量预算、字节对齐计算、DataCopyPad 尾块参数推算与多核切分块数均衡计算四个工具。纯 Python 标准库实现，无需 API Key，不访问网络。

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

- 计算 4096 元素 fp32、3 张量、双缓冲在 192KB UB 下的占用
- 把 1000 按 32 对齐并给出补齐量
- 总元素 1048573、tile 2048、20 核如何分配块数？

## 适用边界与诚实声明

所有工具均为确定性本地计算与格式校验；结果不声明硬件实测认证。
