---
name: ascend-op-contract-mcp-guide
description: 常见向量算子接口契约查询 MCP（ascend-op-contract-mcp）MCP 连接器使用说明，覆盖全部 4 个工具的用途、参数与边界。
---

# 常见向量算子接口契约查询 MCP 使用指南

标准 stdio MCP 连接器，内置 Add/Sub/Mul/Div/ReLU/GELU/Sigmoid/Tanh/Abs/Sqrt 十种常见向量算子的参考接口契约（元数、dtype、广播语义与数值边界注意事项），支持列表查询、单算子查询、需求一致性核对与两算子对比。

## 可用 MCP 工具

- **list_operator_contracts**：List summaries of all built-in operator contracts.
- **get_operator_contract**：Get full contract for one operator key.
- **validate_operator_request**：Check dtype/broadcast requirements against contract.
- **compare_operators**：Compare arity, dtypes and broadcast support of two operators.

## 使用示例

典型对话示例：
- GELU 和 ReLU 的参考接口契约有什么区别？
- 核对 sqrt 用 fp32 不带广播是否符合参考契约

也可直接通过 stdio JSON-RPC 调用 `tools/call`；安装后在支持 MCP 的客户端加载 `mcp.json` 即可（`mcp.json` 已内嵌完整服务端脚本，开箱即用，无需手动 pip install 或配置 API Key）。

## 依赖与安全边界

- 纯 Python 3.9+ 标准库；服务端使用 `-I -u -c` 隔离模式启动。
- 不访问网络、不执行子进程、不修改用户文件；对数组长度、元素范围与非法输入做显式校验并返回 `isError: true`。
- 静态计算与统计核验不替代真实 CANN 编译与 NPU 硬件测试。
