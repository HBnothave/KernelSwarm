"""CANN 算子仓库路径检索 MCP Server（纯标准库 stdio NDJSON，无需 API Key）。"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

SERVER_VERSION = "1.0.0"
DATA_URL = (
    "https://raw.githubusercontent.com/HBnothave/KernelSwarm/main/"
    "ecosystem/cann-repo-lookup/data/repositories.json"
)
CACHE_MAX_AGE = 7 * 24 * 3600
_PLATFORM_HOST = {"GitCode": "gitcode.com", "Gitee": "gitee.com", "GitHub": "github.com"}
_INDEX_CACHE = None

TOOLS = [
    {
        "name": "list_cann_repositories",
        "description": "列出 CANN/Ascend 离线索引收录的全部公开仓库、固定 commit、路径数量、用途与维护状态（是否已停止维护）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "platform": {
                    "type": "string",
                    "enum": ["", "GitCode", "Gitee", "GitHub"],
                    "description": "可选平台过滤，默认全部",
                }
            },
            "required": [],
        },
    },
    {
        "name": "search_cann_paths",
        "description": (
            "在固定 commit 的 CANN 公开仓库离线索引中按关键词检索代码路径并排序，"
            "返回精确到 commit 的 blob 永久链接与 blob SHA；对 add/addmm、relu/prelu 做 token 精确区分。"
            "只检索路径，不抓取或执行第三方代码。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "检索词，如 Add、ReLU、GELU、tiling、vectorize，少于 200 字"},
                "platform": {
                    "type": "string",
                    "enum": ["", "GitCode", "Gitee", "GitHub"],
                    "description": "可选平台过滤，默认全部",
                },
                "repo": {"type": "string", "description": "可选仓库 id 过滤，如 ops-math、ops-nn、asc-devkit"},
                "limit": {"type": "integer", "description": "返回条数上限，默认 20，最大 100"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "find_operator_reference",
        "description": "按算子名（如 Add、ReLU、GELU、MatMul）查找参考实现并分类为 kernel 核函数、host/tiling 主机侧、头文件接口、cmake 构建与示例样例。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "operator": {"type": "string", "description": "算子名，如 Add / ReLU / GELU / MatMul"},
                "limit_per_group": {"type": "integer", "description": "每类返回上限，默认 8，最大 30"},
            },
            "required": ["operator"],
        },
    },
    {
        "name": "lookup_cann_path",
        "description": "按路径前缀或子串精确定位 CANN 索引条目（例如 math/add/op_kernel），返回 commit 固定链接。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path_prefix": {"type": "string", "description": "路径前缀或包含的子串"},
                "repo": {"type": "string", "description": "可选仓库 id 过滤"},
                "limit": {"type": "integer", "description": "返回条数上限，默认 30，最大 100"},
            },
            "required": ["path_prefix"],
        },
    },
]


def _cache_path() -> Path:
    return Path.home() / ".cache" / "cann-repo-finder" / "repositories.json"


def _load_index(force: bool = False):
    global _INDEX_CACHE
    if _INDEX_CACHE is not None and not force:
        return _INDEX_CACHE
    candidates = []
    if "__file__" in globals():
        candidates.append(Path(__file__).resolve().parent / "data" / "repositories.json")
    candidates.append(Path.cwd() / "data" / "repositories.json")
    cache = _cache_path()
    candidates.append(cache)
    for p in candidates:
        try:
            if p.is_file() and (p == cache or time.time() - p.stat().st_mtime < CACHE_MAX_AGE):
                data = json.loads(p.read_text(encoding="utf-8"))
                if data.get("entries"):
                    _INDEX_CACHE = data
                    return data
        except (OSError, ValueError):
            continue
    try:
        req = urllib.request.Request(DATA_URL, headers={"User-Agent": "cann-repo-finder-mcp/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("entries"):
            try:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
            _INDEX_CACHE = data
            return data
    except Exception:
        pass
    for p in candidates:
        try:
            if p.is_file():
                data = json.loads(p.read_text(encoding="utf-8"))
                if data.get("entries"):
                    _INDEX_CACHE = data
                    return data
        except (OSError, ValueError):
            continue
    raise RuntimeError("未找到本地 CANN 路径索引且从 GitHub 拉取失败；请检查网络或附带 data/repositories.json")


def _blob_url(repo: dict, path: str) -> str:
    host = _PLATFORM_HOST.get(repo.get("platform", ""), "github.com")
    commit = repo.get("commit", "")
    return f"https://{host}/{repo['owner']}/{repo['name']}/blob/{commit}/{path}"


def _search(query: str, platform: str = "", repo_id: str = "", limit: int = 20):
    if not isinstance(query, str) or len(query.strip()) == 0 or len(query) > 200:
        raise ValueError("query 须为 1–200 字的非空字符串")
    if platform not in ("", "GitCode", "Gitee", "GitHub"):
        raise ValueError("platform 须为 GitCode / Gitee / GitHub 或空字符串")
    data = _load_index()
    repos = {r["id"]: r for r in data.get("repositories", [])}
    terms = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]+", query.lower())
    aliases = {"加法": "add", "激活": "activation", "样例": "sample", "分块": "tiling", "框架": "pytorch"}
    terms = [aliases.get(t, t) for t in terms]
    limit = max(1, min(int(limit), 100))
    rows = []
    for entry in data.get("entries", []):
        repo = repos.get(entry["repo"])
        if not repo or (platform and repo["platform"] != platform) or (repo_id and repo["id"] != repo_id):
            continue
        path = entry["path"]
        tokens = set(re.findall(r"[a-z0-9]+", path.lower()))
        score = 0
        matched = []
        for term in terms:
            exact = term in tokens
            if exact or (term not in ("add", "relu", "gelu") and term in path.lower()):
                score += 12 if exact else 5
                if term in path.lower().split("/"):
                    score += 30
                matched.append(term)
        if terms and not score:
            continue
        item = {
            "repo": entry["repo"],
            "repo_name": f"{repo['owner']}/{repo['name']}",
            "platform": repo["platform"],
            "path": path,
            "url": _blob_url(repo, path),
            "commit": repo.get("commit", ""),
            "blob_sha": entry.get("blob_sha") or entry.get("sha") or "",
            "score": score,
            "matched": matched,
            "compatibility": "仅路径命中；需核对源码、CANN 配套版本和目标设备",
        }
        if repo.get("maintenance"):
            item["maintenance"] = repo["maintenance"]
        rows.append(item)
    rows.sort(key=lambda x: (-x["score"], len(x["path"]), x["path"]))
    return {"query": query, "indexed_at": data.get("indexed_at", ""), "count": len(rows), "results": rows[:limit]}


def _call_tool(name: str, args: dict) -> dict:
    args = args or {}
    if name == "list_cann_repositories":
        data = _load_index()
        pf = args.get("platform", "")
        repos = []
        for r in data.get("repositories", []):
            if pf and r.get("platform") != pf:
                continue
            repos.append({
                "id": r["id"],
                "name": f"{r['owner']}/{r['name']}",
                "platform": r["platform"],
                "purpose": r.get("purpose", ""),
                "commit": r.get("commit", ""),
                "indexed_paths": r.get("indexed_paths", 0),
                "maintenance": r.get("maintenance", "正常维护（以索引时间为准）"),
            })
        return {"indexed_at": data.get("indexed_at", ""), "count": len(repos), "repositories": repos}
    if name == "search_cann_paths":
        return _search(
            args.get("query", ""),
            args.get("platform", ""),
            args.get("repo", ""),
            int(args.get("limit", 20)),
        )
    if name == "find_operator_reference":
        op = str(args.get("operator", "")).strip()
        if not op:
            raise ValueError("operator 不能为空")
        lim = max(1, min(int(args.get("limit_per_group", 8)), 30))
        res = _search(op, "", "", 400)["results"]
        groups = {"kernel_kernel_files": [], "host_tiling_and_impl": [], "headers_and_api": [],
                  "build_cmake": [], "samples_and_tests": [], "other_matched_paths": []}
        for r in res:
            p = r["path"].lower()
            if "kernel" in p and p.endswith((".cpp", ".h")) and "test" not in p:
                g = "kernel_kernel_files"
            elif any(k in p for k in ("tiling", "host", "op_host", "_def.cpp")):
                g = "host_tiling_and_impl"
            elif p.endswith((".h", ".hpp")) and "test" not in p:
                g = "headers_and_api"
            elif "cmake" in p or p.endswith("cmakelists.txt"):
                g = "build_cmake"
            elif any(k in p for k in ("sample", "test", "example", "demo")):
                g = "samples_and_tests"
            else:
                g = "other_matched_paths"
            if len(groups[g]) < lim:
                groups[g].append(r)
        return {"operator": op, "groups": groups}
    if name == "lookup_cann_path":
        prefix = str(args.get("path_prefix", "")).strip().lstrip("/").lower()
        if not prefix:
            raise ValueError("path_prefix 不能为空")
        data = _load_index()
        repos = {r["id"]: r for r in data.get("repositories", [])}
        repo_id = args.get("repo", "")
        limit = max(1, min(int(args.get("limit", 30)), 100))
        out = []
        for e in data.get("entries", []):
            if repo_id and e["repo"] != repo_id:
                continue
            p = e["path"]
            if prefix in p.lower():
                r = repos[e["repo"]]
                out.append({"repo": e["repo"], "path": p, "url": _blob_url(r, p), "commit": r.get("commit", "")})
                if len(out) >= limit:
                    break
        return {"path_prefix": args.get("path_prefix"), "count": len(out), "results": out}
    raise ValueError(f"未知工具: {name}")


def _reply(msg_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(req, dict):
            continue
        method = req.get("method", "")
        has_id = "id" in req and req.get("id") is not None
        msg_id = req.get("id")
        if method.startswith("notifications/"):
            continue
        try:
            if method == "initialize":
                params = req.get("params") or {}
                proto = params.get("protocolVersion", "2024-11-05")
                _reply(msg_id, {
                    "protocolVersion": proto,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "cann-repo-finder", "version": SERVER_VERSION},
                })
            elif method == "ping":
                _reply(msg_id, {})
            elif method == "tools/list":
                _reply(msg_id, {"tools": TOOLS})
            elif method == "tools/call":
                params = req.get("params") or {}
                try:
                    payload = _call_tool(params.get("name", ""), params.get("arguments") or {})
                    _reply(msg_id, {
                        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                        "isError": False,
                    })
                except Exception as exc:
                    _reply(msg_id, {
                        "content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}],
                        "isError": True,
                    })
            elif has_id:
                _reply(msg_id, error={"code": -32601, "message": f"Method not found: {method}"})
        except BrokenPipeError:
            break
        except Exception as exc:
            if has_id:
                _reply(msg_id, error={"code": -32603, "message": str(exc)})


if __name__ == "__main__":
    main()
