"""KernelSwarm-derived self-contained openJiuwen Tool definitions."""
from __future__ import annotations

import math
import re
from openjiuwen.core.foundation.tool import Tool, ToolCard


import hashlib
import re

REQUIRED_DEFAULT = ["operator", "atol", "rtol", "passed"]

def sha256_text(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def check_report_fields(report, required=None):
    if not isinstance(report, dict):
        raise ValueError("report must be a JSON object")
    keys = list(required) if required else list(REQUIRED_DEFAULT)
    missing = []
    for k in keys:
        cur = report
        found = True
        for part in str(k).split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                found = False
                break
        if not found:
            missing.append(k)
    finite_ok = True
    for k in ("max_abs_error", "mean_abs_error"):
        if k in report and isinstance(report[k], (int, float)):
            import math
            if not math.isfinite(report[k]):
                finite_ok = False
    passed_val = report.get("passed", report.get("pass"))
    return {"valid": not missing and finite_ok, "missing_fields": missing, "numeric_finite_ok": finite_ok,
            "gate_pass_flag": passed_val if isinstance(passed_val, bool) else None,
            "checked_keys": keys}

def validate_sha256_list(items):
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list of {path, sha256}")
    seen = set()
    dup = []
    bad = []
    for i, it in enumerate(items):
        if not isinstance(it, dict) or not isinstance(it.get("path"), str) or not it.get("path"):
            bad.append({"index": i, "reason": "missing path"})
            continue
        p = it["path"]
        h = str(it.get("sha256", "")).lower()
        if not re.fullmatch(r"[0-9a-f]{64}", h):
            bad.append({"path": p, "reason": "sha256 must be 64 lowercase hex chars"})
        if p in seen:
            dup.append(p)
        seen.add(p)
    return {"count": len(items), "unique_paths": len(seen), "valid": not bad and not dup,
            "duplicates": dup, "bad_entries": bad}



class Sha256ManifestTool(Tool):
    def __init__(self) -> None:
        super().__init__(ToolCard(id="sha256_manifest_builder", name="sha256_manifest_builder", description='输入一组 {path, content} 文件相对路径与文本内容，计算每个文件的 UTF-8 SHA-256 与字节大小，拒绝包含 .. 或绝对路径的非法路径，输出排序后的哈希清单。', input_params={"type": "object", "properties": {"files": {"type": "array", "description": "列表元素格式：{\"path\": \"src/kernel.asc\", \"content\": \"...\"}"}}, "required": ["files"]}))

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        try:
            args = inputs if isinstance(inputs, dict) else {}
            fl = args.get("files")
            if not isinstance(fl, list) or not fl or len(fl) > 200:
                raise ValueError("files must be a list of 1..200 items")
            items = []
            seen = set()
            for it in fl:
                if not isinstance(it, dict):
                    raise ValueError("each item must be an object with path and content")
                p = str(it.get("path", "")).replace("\\", "/")
                if not p or p.startswith("/") or ".." in p.split("/"):
                    raise ValueError(f"unsafe relative path: {p}")
                if p in seen:
                    raise ValueError(f"duplicate path: {p}")
                seen.add(p)
                content = it.get("content", "")
                if not isinstance(content, str):
                    raise ValueError(f"content must be string for {p}")
                raw = content.encode("utf-8")
                items.append({"path": p, "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw)})
            items.sort(key=lambda x: x["path"])
            out = {"manifest": items, "count": len(items)}
            return {"success": True, **out}
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return {"success": False, "error": str(exc)}

