---
name: ascend-ub-calc-mcp-guide
description: 昇腾 UB 与对齐参数计算 MCP（ascend-ub-calc-mcp）MCP 连接器使用说明，覆盖全部 4 个工具的用途、参数与边界。
---

# 昇腾 UB 与对齐参数计算 MCP 使用指南

标准 stdio MCP 连接器，提供 UB 多缓冲容量预算、字节对齐计算、DataCopyPad 尾块参数推算与多核切分块数均衡计算四个工具。纯 Python 标准库实现，无需 API Key，不访问网络。

## 可用 MCP 工具

- **ub_budget**：Compute aligned UB occupancy for elementwise tensor buffers.
- **align_tile**：Align integer element/byte count to specified alignment.
- **copy_pad_params**：Compute DataCopyPad alignment and padding parameters.
- **core_split_plan**：Compute multi-core chunk distribution and tail chunk size.

## 使用示例

典型对话示例：
- 计算 4096 元素 fp32、3 张量、双缓冲在 192KB UB 下的占用
- 把 1000 按 32 对齐并给出补齐量

也可直接通过 stdio JSON-RPC 调用 `tools/call`；安装后在支持 MCP 的客户端加载 `mcp.json` 即可（`mcp.json` 已内嵌完整服务端脚本，开箱即用，无需手动 pip install 或配置 API Key）。

## 依赖与安全边界

- 纯 Python 3.9+ 标准库；服务端使用 `-I -u -c` 隔离模式启动。
- 不访问网络、不执行子进程、不修改用户文件；对数组长度、元素范围与非法输入做显式校验并返回 `isError: true`。
- 静态计算与统计核验不替代真实 CANN 编译与 NPU 硬件测试。
