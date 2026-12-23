"""Offline, commit-pinned repository path retrieval. Never executes repository code."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import quote

DATA = Path(__file__).parent / "data" / "repositories.json"
CATALOG = [
    {"id": "ops-math", "platform": "GitCode", "owner": "cann", "name": "ops-math", "purpose": "数学算子、Add 与逐元素计算", "tags": ["Add", "math", "逐元素", "加法"]},
    {"id": "ops-nn", "platform": "GitCode", "owner": "cann", "name": "ops-nn", "purpose": "神经网络算子与激活函数", "tags": ["ReLU", "GELU", "activation", "激活"]},
    {"id": "ops-transformer", "platform": "GitCode", "owner": "cann", "name": "ops-transformer", "purpose": "Transformer 与融合算子参考", "tags": ["attention", "moe", "融合", "transformer"]},
    {"id": "asc-devkit", "platform": "GitCode", "owner": "cann", "name": "asc-devkit", "purpose": "Ascend C 开发工具、API 与样例", "tags": ["AscendC", "tiling", "API", "工具"]},
    {"id": "gitee-api", "platform": "Gitee", "owner": "ascend", "name": "ascendc-api-adv", "purpose": "高阶 API 历史实现；仓库已标注停止维护", "tags": ["API", "GELU", "Softmax", "Matmul"], "maintenance": "停止维护；仅作历史参考"},
    {"id": "gitee-samples", "platform": "Gitee", "owner": "ascend", "name": "samples", "purpose": "Ascend 开发样例；与 GitHub 入口分别记录版本", "tags": ["Add", "AscendC", "sample", "样例"]},
    {"id": "github-samples", "platform": "GitHub", "owner": "Ascend", "name": "samples", "purpose": "ACL 与自定义算子样例", "tags": ["Add", "AscendC", "sample", "样例"]},
    {"id": "pytorch", "platform": "GitHub", "owner": "Ascend", "name": "pytorch", "purpose": "TorchNPU 适配、测试及版本配套", "tags": ["torch_npu", "pytorch", "profiling", "框架"]},
]


def repository_url(repo):
    host = {"GitCode": "gitcode.com", "Gitee": "gitee.com", "GitHub": "github.com"}[repo["platform"]]
    return f"https://{host}/{repo['owner']}/{repo['name']}"


def load_index(path=None):
    try:
        return json.loads(Path(path or DATA).read_text("utf-8"))
    except (OSError, ValueError):
        return {"schema": "kernelswarm-repos-v1", "repositories": [], "entries": [], "scope": "尚未生成索引"}


def search(query="", platform="", limit=30, *, index=None):
    """Rank verified paths, not invented source contents or inferred compatibility."""
    if len(query) > 200 or platform not in ("", "GitCode", "Gitee", "GitHub"):
        raise ValueError("检索词应少于 200 字，平台须为 GitCode / Gitee / GitHub")
    data = index if index is not None else load_index()
    repos = {r["id"]: r for r in data.get("repositories", [])}
    terms = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]+", query.lower())
    aliases = {"加法": "add", "激活": "activation", "样例": "sample", "分块": "tiling", "框架": "pytorch"}
    terms = [aliases.get(t, t) for t in terms]
    rows = []
    for entry in data.get("entries", []):
        repo = repos.get(entry["repo"])
        if not repo or (platform and repo["platform"] != platform):
            continue
        path = entry["path"]
        tokens = set(re.findall(r"[a-z0-9]+", path.lower()))
        name = path.rsplit("/", 1)[-1].lower()
        score, reasons = 0, []
        for term in terms:
            # Add must not match addmm; ReLU must not match GELU or PReLU.
            exact = term in tokens
            if exact or (term not in ("add", "relu", "gelu") and term in path.lower()):
                score += 12 if exact else 5
                if term in path.lower().split("/"):
                    score += 30
                reasons.append(term)
        if terms and not score:
            continue
        score += 4 if name in ("readme.md", "readme_cn.md") else 0
        score += 2 if "/op_kernel/" in path or "/kernel/" in path else 0
        score -= 3 if repo.get("maintenance") else 0
        url = repo["url"] + "/blob/" + repo["commit"] + "/" + quote(path, safe="/")
        rows.append({**entry, "platform": repo["platform"], "repository": repo["owner"] + "/" + repo["name"],
                     "url": url, "commit": repo["commit"], "indexed_at": repo["indexed_at"],
                     "maintenance": repo.get("maintenance", "未据此判断维护状态"), "score": score,
                     "matched": sorted(set(reasons)), "compatibility": "仅路径命中；需核对源码、CANN 配套版本和目标设备"})
    rows.sort(key=lambda r: (-r["score"], len(r["path"]), r["repo"], r["path"]))
    return {"query": query, "platform": platform, "total": len(rows), "results": rows[:max(1, min(100, limit))],
            "indexed_at": data.get("indexed_at"), "scope": "离线 commit 快照的代码路径检索，不是全文或语义检索；不自动导入执行第三方代码"}


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Search commit-pinned CANN/Ascend repository paths.")
    p.add_argument("query", help="如 Add / ReLU / GELU / tiling")
    p.add_argument("--platform", default="", choices=["", "GitCode", "Gitee", "GitHub"])
    p.add_argument("--limit", type=int, default=10)
    args = p.parse_args(argv)
    try:
        result = search(args.query, args.platform, args.limit)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    keep = []
    for row in result["results"]:
        keep.append({k: row[k] for k in ("repo", "path", "url", "commit", "blob_sha", "score", "matched", "compatibility") if k in row})
    print(json.dumps({"query": result["query"], "total": result["total"], "indexed_at": result["indexed_at"],
                      "scope": result["scope"], "results": keep}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
