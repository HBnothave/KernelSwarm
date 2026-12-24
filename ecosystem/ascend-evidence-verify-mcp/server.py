"""ascend-evidence-verify-mcp - standalone stdio MCP server (pure Python standard library)."""
import hashlib
import json
import math
import re
import sys

SERVER_VERSION = "1.0.0"
TOOLS = [
  {
    "name": "sha256_text",
    "description": "Compute SHA-256 hex digest of UTF-8 text.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "text": {
          "type": "string"
        }
      },
      "required": [
        "text"
      ]
    }
  },
  {
    "name": "validate_precision_report",
    "description": "Check required fields and finite numbers in precision JSON.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "report": {
          "type": "object"
        },
        "required": {
          "type": "array"
        }
      },
      "required": [
        "report"
      ]
    }
  },
  {
    "name": "validate_benchmark_report",
    "description": "Recompute timing stats from samples_ms and cross-check reported median_ms.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "report": {
          "type": "object"
        }
      },
      "required": [
        "report"
      ]
    }
  },
  {
    "name": "validate_sha256_list",
    "description": "Validate a list of {path, sha256} manifest entries.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "items": {
          "type": "array"
        }
      },
      "required": [
        "items"
      ]
    }
  }
]


import math

def bench_stats(samples, precision_passed=True, scope="npu", warmup=3):
    if not isinstance(samples, list) or len(samples) < 3:
        raise ValueError("samples must contain at least 3 timing values (ms)")
    if len(samples) > 10000:
        raise ValueError("samples exceeds 10000 limit")
    vals = []
    for v in samples:
        f = float(v)
        if not math.isfinite(f) or f <= 0:
            raise ValueError("timing samples must be positive finite numbers (ms)")
        vals.append(f)
    ordered = sorted(vals)
    n = len(vals)
    med = (ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0)
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / max(1, n - 1)
    cv = math.sqrt(var) / mean if mean > 0 else 0.0
    p90 = ordered[min(n - 1, int(math.ceil(0.9 * n)) - 1)]
    warnings = []
    if not precision_passed:
        warnings.append("Precision gate NOT passed; performance numbers must not be published as valid comparisons.")
    if n < 9:
        warnings.append("Sample count < 9; KernelSwarm convention uses warmup=3 and >=9 retained samples.")
    if cv > 0.05:
        warnings.append("Coefficient of variation > 5%; timing noise is high, re-measure under stable load.")
    return {
        "count": n, "median_ms": round(med, 6), "mean_ms": round(mean, 6),
        "min_ms": round(min(vals), 6), "max_ms": round(max(vals), 6),
        "p90_ms": round(p90, 6), "cv": round(cv, 6),
        "precision_passed": bool(precision_passed), "warmup": int(warmup),
        "scope": scope,
        "publishable": bool(precision_passed) and n >= 9 and cv <= 0.05,
        "warnings": warnings,
        "scope_note": "Statistics are computed on provided timing arrays only; scope declares origin (npu vs cpu) and is not independent hardware proof."
    }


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


def _dispatch(name, args):
    if name == "sha256_text":
        return {"text_length": len(str(args.get("text", ""))), "sha256": sha256_text(args.get("text", ""))}
    if name == "validate_precision_report":
        return check_report_fields(args.get("report"), args.get("required"))
    if name == "validate_benchmark_report":
        rep = args.get("report")
        if not isinstance(rep, dict) or "samples_ms" not in rep:
            raise ValueError("report must be an object containing samples_ms list")
        st = bench_stats(rep["samples_ms"], bool(rep.get("precision_passed", False)), str(rep.get("scope", "unknown")), int(rep.get("warmup", 3)))
        cross_ok = True
        if "median_ms" in rep:
            cross_ok = abs(float(rep["median_ms"]) - st["median_ms"]) <= max(1e-6, st["median_ms"] * 0.01)
        return {"recomputed": st, "reported_median_matches": cross_ok, "consistent": cross_ok and st["precision_passed"]}
    if name == "validate_sha256_list":
        return validate_sha256_list(args.get("items"))
    raise ValueError("unknown tool: " + str(name))


def _call_tool(name, args):
    out = _dispatch(name, args)
    if out is None:
        raise ValueError("unknown or unhandled tool: " + str(name))
    return out


def _reply(msg_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.buffer.write((json.dumps(msg, ensure_ascii=True) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def main():
    for raw in sys.stdin.buffer:
        raw = raw.decode("utf-8", "replace").strip()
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
                    "serverInfo": {"name": "ascend-evidence-verify-mcp", "version": SERVER_VERSION},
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
