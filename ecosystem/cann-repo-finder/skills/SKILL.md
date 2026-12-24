---
name: cann-repo-finder-guide
description: CANN 算子仓库检索连接器的使用指南：通过 list_cann_repositories、search_cann_paths、find_operator_reference、lookup_cann_path 四个 MCP 工具查找 commit 固定的 CANN 参考路径。当需要查找昇腾算子源码位置或引用链接时使用。
---

# CANN 算子仓库检索使用指南

## 能力边界

本连接器提供**固定 commit 的文件路径检索与永久链接生成**，不抓取源码全文、不执行第三方仓库代码。路径命中不等于跨 CANN 版本或跨 SoC 兼容，引用前须核对源码与目标环境。

## 工具与输入输出

1. `list_cann_repositories`（可选 `platform`: GitCode/Gitee/GitHub）
   - 返回：仓库 id、`owner/name`、平台、commit、收录路径数、用途和维护状态（含已停止维护标注）
2. `search_cann_paths`（必填 `query`；可选 `platform`、`repo`、`limit` 默认 20）
   - 返回：按相关性排序的路径列表，每条含 `path`、`url`（commit 永久链接）、`commit`、`blob_sha`、`score`
   - 对 `add`/`addmm`、`relu`/`prelu`/`gelu` 做精确 token 区分，避免误匹配
3. `find_operator_reference`（必填 `operator`，如 `Add` / `ReLU` / `GELU` / `MatMul`；可选 `limit_per_group`）
   - 返回：按 `kernel_kernel_files`、`host_tiling_and_impl`、`headers_and_api`、`build_cmake`、`samples_and_tests` 分组的结果
4. `lookup_cann_path`（必填 `path_prefix`；可选 `repo`、`limit`）
   - 返回：指定路径前缀/子串下的精确条目列表

## 推荐流程

- 先调 `list_cann_repositories` 了解索引范围与哪些仓库已停止维护
- 再调 `find_operator_reference` 一次性拿到分好类的参考路径，或 `search_cann_paths` 定向检索
- 回复用户时附上完整 `url`（已含 commit），并提醒“仅为路径命中，需核对源码与版本兼容性”
