#!/usr/bin/env python3
"""kernelswarm-manifest: per-file SHA-256 manifest with a verifier."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

SCHEMA = "kernelswarm-manifest-v1"
NAME = "manifest.json"


def build(root: Path) -> dict:
    root = root.resolve()
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel == NAME:
            continue
        data = p.read_bytes()
        files.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return {"schema": SCHEMA, "algorithm": "sha256", "file_count": len(files), "files": files}


def verify(root: Path) -> dict:
    root = root.resolve()
    manifest = json.loads((root / NAME).read_text("utf-8"))
    expected = {f["path"]: f for f in manifest.get("files", [])}
    actual = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel == NAME:
            continue
        data = p.read_bytes()
        actual[rel] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    modified = [k for k in expected if k in actual and actual[k] != {"bytes": expected[k].get("bytes"), "sha256": expected[k].get("sha256")}]
    missing = [k for k in expected if k not in actual]
    extra = [k for k in actual if k not in expected]
    return {"ok": not (modified or missing or extra), "modified": modified, "missing": missing, "extra": extra}


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate or verify a per-file SHA-256 manifest.")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen"); g.add_argument("root")
    v = sub.add_parser("verify"); v.add_argument("root")
    args = p.parse_args(argv)
    root = Path(args.root)
    if args.cmd == "gen":
        m = build(root)
        (root / NAME).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "manifest": str(root / NAME), "file_count": m["file_count"]}, ensure_ascii=False))
        return 0
    result = verify(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
