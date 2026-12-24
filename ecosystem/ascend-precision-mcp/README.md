# 数值精度误差与边界用例 MCP (ascend-precision-mcp)

标准 stdio MCP 连接器，提供数组混合容差核验、容差初值建议、典型非对齐/素数边界形状生成与门禁放行阈值复核四个工具。纯标准库实现，无需 numpy 或网络。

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

- 帮我核验这组 reference 和 actual 数组是否过精度门禁
- 生成一批非 32 字节对齐的边界测试元素数
- 根据这组相对误差给个 fp32 初始容差建议

## 适用边界与诚实声明

所有工具均为确定性本地计算与格式校验；结果不声明硬件实测认证。
