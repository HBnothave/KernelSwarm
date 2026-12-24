---
name: ascend-c-lint-mcp-guide
description: Ascend C 源码静态规则扫描 MCP（ascend-c-lint-mcp）MCP 连接器使用说明，覆盖全部 4 个工具的用途、参数与边界。
---

# Ascend C 源码静态规则扫描 MCP 使用指南

标准 stdio MCP 连接器，提供 Ascend C 源码规则体检、队列 EnQue/DeQue 配对计数、规则目录查询与非整除尾块风险预估四个工具。纯本地文本分析，不编译不执行任何代码。

## 可用 MCP 工具

- **scan_ascend_source**：Run heuristic lint rules on Ascend C source text.
- **check_queue_pairs**：Count EnQue/DeQue per queue variable in source text.
- **list_lint_rules**：List supported lint rule ids, severities and titles.
- **estimate_tail_risk**：Estimate tail non-alignment severity for elements and dtype_bytes.

## 使用示例

典型对话示例：
- 扫描这段 Ascend C 代码里有没有未对齐 DataCopy
- 检查队列 inQueue 的 EnQue 和 DeQue 次数是否一致

也可直接通过 stdio JSON-RPC 调用 `tools/call`；安装后在支持 MCP 的客户端加载 `mcp.json` 即可（`mcp.json` 已内嵌完整服务端脚本，开箱即用，无需手动 pip install 或配置 API Key）。

## 依赖与安全边界

- 纯 Python 3.9+ 标准库；服务端使用 `-I -u -c` 隔离模式启动。
- 不访问网络、不执行子进程、不修改用户文件；对数组长度、元素范围与非法输入做显式校验并返回 `isError: true`。
- 静态计算与统计核验不替代真实 CANN 编译与 NPU 硬件测试。
