"""Refresh allowlisted public Git trees; checkout and code execution are never used."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kernelswarm.repositories import CATALOG, DATA, load_index, repository_url


def git(*args, timeout=180):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    p = subprocess.run(["git", "-c", "credential.helper=", *args], capture_output=True, timeout=timeout, env=env)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace")[-500:])
    return p.stdout


def refresh(repo):
    at = datetime.now(timezone.utc).isoformat()
    base = {**repo, "url": repository_url(repo), "checked_at": at}
    cache = ROOT / ".build/repo-mirrors" / repo["id"]
    try:
        if cache.exists():
            git("--git-dir=" + str(cache), "fetch", "--depth=1", "origin", "HEAD")
            ref = "FETCH_HEAD"
        else:
            cache.parent.mkdir(parents=True, exist_ok=True)
            git("clone", "--bare", "--depth=1", "--filter=blob:none", "--single-branch", base["url"] + ".git", str(cache))
            ref = "HEAD"
        commit = git("--git-dir=" + str(cache), "rev-parse", ref).decode().strip()
        raw = git("--git-dir=" + str(cache), "ls-tree", "-rz", commit)
        entries = []
        for item in raw.split(b"\0"):
            if not item:
                continue
            meta, path_bytes = item.split(b"\t", 1)
            mode, kind, sha = meta.decode().split()
            path = path_bytes.decode("utf-8", "replace")
            if kind != "blob" or not path.endswith((".md", ".cpp", ".h", ".asc", ".py", ".rst")):
                continue
            if not re.search(r"(?i)(add|relu|gelu|tiling|ascendc|profil|compatibility|readme|license|version)", path):
                continue
            entries.append({"repo": repo["id"], "path": path, "blob_sha": sha, "mode": mode})
        base.update(status="indexed", commit=commit, indexed_at=at, indexed_paths=len(entries),
                    tree_sha256=hashlib.sha256(raw).hexdigest(),
                    license="请查阅该 commit 下的 LICENSE；本索引不包含第三方源码正文")
        return base, entries
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {**base, "status": "unreachable", "error": str(exc)[:500]}, []


if __name__ == "__main__":
    old = load_index()
    repos, entries = [], []
    with ThreadPoolExecutor(4) as pool:
        for r, rows in pool.map(refresh, CATALOG):
            if r["status"] != "indexed":
                prev = next((p for p in old.get("repositories", []) if p["id"] == r["id"] and p.get("commit")), None)
                if prev:
                    r = {**prev, "status": "cached", "checked_at": r["checked_at"], "error": r["error"]}
                    rows = [p for p in old["entries"] if p["repo"] == r["id"]]
            repos.append(r); entries.extend(rows)
            print(r["id"], r["status"], len(rows), r.get("commit", ""), flush=True)
    data = {"schema": "kernelswarm-repos-v1", "indexed_at": datetime.now(timezone.utc).isoformat(),
            "repositories": repos, "entries": entries}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(DATA)
    out = ROOT / "evidence/repositories"
    out.mkdir(parents=True, exist_ok=True)
    (out / "catalog.json").write_text(json.dumps({**data, "entries": [], "index_sha256": hashlib.sha256(DATA.read_bytes()).hexdigest()}, ensure_ascii=False, indent=2), "utf-8")
