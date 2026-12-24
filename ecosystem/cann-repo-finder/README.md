# CANN 算子仓库检索连接器 (cann-repo-finder)

标准 MCP 连接器（`package_type: mcp`，`stdio-mcp`）。无需任何 API Key，纯 Python 标准库实现。

## 工具列表

| MCP 工具 | 输入 | 输出 |
|---|---|---|
| `list_cann_repositories` | `platform?` | 8 个收录仓库的 commit、路径数、用途、维护状态 |
| `search_cann_paths` | `query, platform?, repo?, limit?` | 排序后的路径列表与 commit 永久链接 |
| `find_operator_reference` | `operator, limit_per_group?` | 按 kernel/tiling/头文件/cmake/样例分类的结果 |
| `lookup_cann_path` | `path_prefix, repo?, limit?` | 路径前缀/子串精确匹配结果 |

## 数据与离线缓存

- 源码仓内运行：直接读取随包附带的 `data/repositories.json`（固定 commit 快照）
- 通过 `mcp.json` 内联启动时：自动使用 `~/.cache/cann-repo-finder/repositories.json` 缓存（7 天有效期）；缓存缺失或过期时从公开仓库 `https://github.com/HBnothave/KernelSwarm` 拉取一次并落盘；网络不可用时回退已有缓存。
- 只检索文件路径，绝不下载或执行第三方代码。

## 自测

```bash
python tests/test_mcp.py
```

测试通过真实子进程标准输入输出完成 `initialize`、`tools/list`、4 个 `tools/call` 与错误分支校验。
