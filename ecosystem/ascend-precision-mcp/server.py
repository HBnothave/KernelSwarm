"""ascend-precision-mcp - standalone stdio MCP server (pure Python standard library)."""
import hashlib
import json
import math
import re
import sys

SERVER_VERSION = "1.0.0"
TOOLS = [
  {
    "name": "array_error_stats",
    "description": "Mixed-tolerance error stats between reference and actual arrays.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "reference": {
          "type": "array"
        },
        "actual": {
          "type": "array"
        },
        "atol": {
          "type": "number"
        },
        "rtol": {
          "type": "number"
        }
      },
      "required": [
        "reference",
        "actual"
      ]
    }
  },
  {
    "name": "suggest_tolerance",
    "description": "Suggest initial tolerance from observed relative errors.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "rel_errors": {
          "type": "array"
        },
        "dtype": {
          "type": "string"
        }
      },
      "required": [
        "rel_errors"
      ]
    }
  },
  {
    "name": "generate_boundary_shapes",
    "description": "Generate boundary element counts covering alignment tails and powers of two.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "batch": {
          "type": "integer"
        }
      },
      "required": []
    }
  },
  {
    "name": "check_pass_criteria",
    "description": "Check pass criteria from violation ratio and max abs error.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "violation_ratio": {
          "type": "number"
        },
        "max_abs_error": {
          "type": "number"
        },
        "max_allowed_ratio": {
          "type": "number"
        },
        "max_allowed_abs": {
          "type": "number"
        }
      },
      "required": [
        "violation_ratio",
        "max_abs_error"
      ]
    }
  }
]


import math

def _num_list(xs, name="values"):
    if not isinstance(xs, list) or not xs:
        raise ValueError(f"{name} must be a non-empty list")
    if len(xs) > 100000:
        raise ValueError(f"{name} length exceeds 100000 limit")
    out = []
    for v in xs:
        f = float(v)
        if not math.isfinite(f):
            raise ValueError(f"{name} contains non-finite value")
        out.append(f)
    return out

def error_stats(reference, actual, atol=1e-5, rtol=1e-4):
    ref = _num_list(reference, "reference")
    act = _num_list(actual, "actual")
    if len(ref) != len(act):
        raise ValueError("reference and actual must have identical length")
    a = float(atol)
    r = float(rtol)
    if a < 0 or r < 0 or a > 1.0 or r > 1.0:
        raise ValueError("atol and rtol must be within [0, 1]")
    n = len(ref)
    abs_errs = [abs(act[i] - ref[i]) for i in range(n)]
    rel_errs = [abs_errs[i] / max(abs(ref[i]), 1e-12) for i in range(n)]
    viol = []
    for i in range(n):
        bound = a + r * abs(ref[i])
        if abs_errs[i] > bound:
            viol.append(i)
    sorted_abs = sorted(abs_errs)
    max_idx = max(range(n), key=lambda i: abs_errs[i])
    return {
        "count": n,
        "pass": len(viol) == 0,
        "atol": a, "rtol": r,
        "max_abs_error": round(max(abs_errs), 12),
        "mean_abs_error": round(sum(abs_errs) / n, 12),
        "rmse": round(math.sqrt(sum(e * e for e in abs_errs) / n), 12),
        "p95_abs_error": round(sorted_abs[min(n - 1, int(math.ceil(0.95 * n)) - 1)], 12),
        "max_rel_error": round(max(rel_errs), 12),
        "violation_count": len(viol),
        "violation_ratio": round(len(viol) / n, 8),
        "first_violation_indices": viol[:20],
        "max_error_index": max_idx
    }

def suggest_tolerance(rel_errors, dtype="fp32"):
    errs = sorted(_num_list(rel_errors, "rel_errors"))
    if any(e < 0 for e in errs):
        raise ValueError("rel_errors must be non-negative relative error magnitudes")
    d = dtype.lower()
    if d not in ("fp32", "fp16", "bf16"):
        raise ValueError("dtype must be fp32, fp16 or bf16")
    n = len(errs)
    p50 = errs[min(n - 1, int(math.ceil(0.5 * n)) - 1)]
    p95 = errs[min(n - 1, int(math.ceil(0.95 * n)) - 1)]
    p99 = errs[min(n - 1, int(math.ceil(0.99 * n)) - 1)]
    factor = {"fp32": 2.0, "fp16": 3.0, "bf16": 4.0}[d]
    floor = {"fp32": 1e-6, "fp16": 1e-4, "bf16": 5e-3}[d]
    return {
        "dtype": d,
        "percentiles_rel_error": {"p50": round(p50, 10), "p95": round(p95, 10), "p99": round(p99, 10)},
        "suggested_rtol_initial": round(max(floor, p99 * factor), 10),
        "suggested_atol_initial": round(max(floor * 10, max(errs) * 0.001 * factor), 10),
        "method_note": "Initial tolerance = observed p99 * safety factor with dtype floor; atol heuristic assumes normalized magnitude. Must be validated on full test matrix before release."
    }


def _dispatch(name, args):
    if name == "array_error_stats":
        return error_stats(args.get("reference"), args.get("actual"), args.get("atol", 1e-5), args.get("rtol", 1e-4))
    if name == "suggest_tolerance":
        return suggest_tolerance(args.get("rel_errors"), args.get("dtype", "fp32"))
    if name == "generate_boundary_shapes":
        b = int(args.get("batch", 1))
        if b < 1 or b > 65536:
            raise ValueError("batch must be within 1..65536")
        bases = [1, 7, 8, 15, 31, 32, 33, 63, 64, 65, 127, 255, 256, 257, 1023, 1024, 1025, 4093, 4096, 8191]
        shapes = [[b, n] for n in bases]
        return {"batch": b, "count": len(shapes), "shapes": shapes, "rationale": "Covers tiny sizes, exact 32B/64B multiples, non-multiples of 8/32/64 and larger powers of two minus/plus one"}
    if name == "check_pass_criteria":
        vr = float(args.get("violation_ratio", 1))
        me = float(args.get("max_abs_error", 1))
        ar = float(args.get("max_allowed_ratio", 0.0))
        ma = float(args.get("max_allowed_abs", 1e-3))
        if min(vr, me, ar, ma) < 0:
            raise ValueError("metrics and thresholds must be non-negative")
        fails = []
        if vr > ar:
            fails.append("violation_ratio exceeds limit")
        if me > ma:
            fails.append("max_abs_error exceeds limit")
        return {"pass": not fails, "reasons": fails, "inputs": {"violation_ratio": vr, "max_abs_error": me}}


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
                    "serverInfo": {"name": "ascend-precision-mcp", "version": SERVER_VERSION},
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
