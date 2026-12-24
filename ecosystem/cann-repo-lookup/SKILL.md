---
name: cann-repo-lookup
description: 在固定 commit 的 CANN / Ascend 公开仓库离线索引（8 个仓库、约 6 千条算子相关路径）中检索参考路径；只做路径检索，不抓取也不执行第三方代码。
---

# CANN 仓库路径检索 (cann-repo-lookup)

按算子名或关键词，在固定 commit 的快照里找参考实现的路径，并给出可点开的 commit 链接。它是「找线索」，不是「读源码」。

## 何时使用

- 想确认某个算子（Add / ReLU / GELU 等）在 CANN 仓库里大致位于哪个目录
- 需要可追溯的引用：仓库、commit、路径、blob SHA
- 需要知道哪些仓库已停止维护（会在结果里标注）

## 输入

检索词（如 `Add`、`ReLU`、`GELU`、`tiling`），可选平台过滤（GitCode / Gitee / GitHub）。

## 输出

```json
{"query":"Add","total":412,"indexed_at":"...",
 "scope":"离线 commit 快照的代码路径检索，不是全文或语义检索；不自动导入执行第三方代码",
 "results":[{"repo":"ops-math","path":"math/add/op_kernel/add_common.h",
             "url":"https://gitcode.com/cann/ops-math/blob/<commit>/...",
             "commit":"...","blob_sha":"...","score":46,"matched":["add"],
             "compatibility":"仅路径命中；需核对源码、CANN 配套版本和目标设备"}]}
```

## 用法

```bash
python lookup.py Add --limit 5
python lookup.py ReLU --platform GitCode --limit 5
```

## 规则与边界

- 只检索「路径」，不做全文、语义检索；命中不代表接口兼容
- 索引是离线快照（固定 commit + blob SHA），不会访问网络
- 对 `add` / `addmm`、`relu` / `gelu` 这类前缀混淆做精确 token 匹配
- 停止维护的仓库（Gitee ascend/ascendc-api-adv）会被标注为历史参考
- 不拉取、不执行仓库源码

## 使用示例

```bash
python lookup.py Add --limit 1
```

实测返回首条结果（固定 commit 永久链接，无需联网）：

```json
{
  "repo": "ops-math",
  "path": "math/add/README.md",
  "url": "https://gitcode.com/cann/ops-math/blob/ff60290a47990d2802388410769fda7e46754f66/math/add/README.md",
  "commit": "ff60290a47990d2802388410769fda7e46754f66",
  "blob_sha": "108fc5576d81d49a3612a9ee86a9c4f69cfa5c50",
  "score": 46,
  "matched": [
    "add"
  ],
  "compatibility": "仅路径命中；需核对源码、CANN 配套版本和目标设备"
}
```
