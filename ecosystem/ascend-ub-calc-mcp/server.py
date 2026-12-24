"""ascend-ub-calc-mcp - standalone stdio MCP server (pure Python standard library)."""
import hashlib
import json
import math
import re
import sys

SERVER_VERSION = "1.0.0"
TOOLS = [
  {
    "name": "ub_budget",
    "description": "Compute aligned UB occupancy for elementwise tensor buffers.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "tile_elements": {
          "type": "integer"
        },
        "dtype_bytes": {
          "type": "integer"
        },
        "tensor_count": {
          "type": "integer"
        },
        "ub_kb": {
          "type": "number"
        },
        "buffers": {
          "type": "integer"
        }
      },
      "required": [
        "tile_elements"
      ]
    }
  },
  {
    "name": "align_tile",
    "description": "Align integer element/byte count to specified alignment.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "n": {
          "type": "integer"
        },
        "align": {
          "type": "integer"
        }
      },
      "required": [
        "n"
      ]
    }
  },
  {
    "name": "copy_pad_params",
    "description": "Compute DataCopyPad alignment and padding parameters.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "elements": {
          "type": "integer"
        },
        "dtype_bytes": {
          "type": "integer"
        },
        "align_bytes": {
          "type": "integer"
        }
      },
      "required": [
        "elements"
      ]
    }
  },
  {
    "name": "core_split_plan",
    "description": "Compute multi-core chunk distribution and tail chunk size.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "total_elements": {
          "type": "integer"
        },
        "tile_elements": {
          "type": "integer"
        },
        "num_cores": {
          "type": "integer"
        }
      },
      "required": [
        "total_elements",
        "tile_elements",
        "num_cores"
      ]
    }
  }
]


import math

def ub_budget(tile_elements, dtype_bytes=4, tensor_count=3, ub_kb=192, buffers=2, align_bytes=32):
    """Compute static UB occupancy for elementwise pipelines (aligned bursts)."""
    tile = int(tile_elements)
    db = int(dtype_bytes)
    tc = int(tensor_count)
    ub_b = float(ub_kb) * 1024.0
    buf = int(buffers)
    if tile <= 0 or db <= 0 or tc <= 0 or ub_b <= 0 or buf < 1 or buf > 4:
        raise ValueError("tile_elements/dtype_bytes/tensor_count/ub_kb must be >0; buffers in 1..4")
    if align_bytes not in (32, 64, 128, 256, 512):
        raise ValueError("align_bytes must be one of 32/64/128/256/512")
    raw_per_tensor = tile * db * buf
    aligned_per_tensor = int(math.ceil(raw_per_tensor / align_bytes) * align_bytes)
    total_bytes = aligned_per_tensor * tc
    limit_bytes = int(ub_b)
    max_total_aligned_per_tensor = limit_bytes // tc
    max_raw = (max_total_aligned_per_tensor // align_bytes) * align_bytes // (db * buf)
    return {
        "tile_elements": tile,
        "dtype_bytes": db,
        "tensor_count": tc,
        "buffers": buf,
        "align_bytes": align_bytes,
        "per_tensor_raw_bytes": raw_per_tensor,
        "per_tensor_aligned_bytes": aligned_per_tensor,
        "total_ub_bytes": total_bytes,
        "ub_limit_bytes": limit_bytes,
        "ub_limit_kb": float(ub_kb),
        "usage_ratio": round(total_bytes / ub_b, 6),
        "fits": total_bytes <= limit_bytes,
        "margin_bytes": int(limit_bytes - total_bytes),
        "suggested_tile_max_under_ub": max(1, int(max_raw)),
        "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
    }


import math

def align_values(n, align=32):
    v = int(n)
    a = int(align)
    if v < 0 or a <= 0:
        raise ValueError("n must be >=0 and align >0")
    aligned = ((v + a - 1) // a) * a
    return {"input": v, "align": a, "aligned": aligned, "padding": aligned - v, "is_aligned": v % a == 0}

def copy_pad_params(elements, dtype_bytes=4, align_bytes=32):
    n = int(elements)
    db = int(dtype_bytes)
    ab = int(align_bytes)
    if n <= 0 or db <= 0 or ab <= 0:
        raise ValueError("elements, dtype_bytes, align_bytes must be positive")
    align_elems = max(1, ab // db)
    aligned_elems = ((n + align_elems - 1) // align_elems) * align_elems
    burst_len_bytes = aligned_elems * db
    tail = n % align_elems
    pad = (align_elems - tail) % align_elems
    blocks = int(math.ceil(burst_len_bytes / 32.0))
    return {
        "elements": n,
        "dtype_bytes": db,
        "align_bytes": ab,
        "align_elements": align_elems,
        "aligned_elements": aligned_elems,
        "pad_elements": pad,
        "copy_pad": {"blockCount": blocks, "blockLenBytes": burst_len_bytes - 32 * max(0, blocks - 1) if blocks > 1 else burst_len_bytes, "burstLenBlocks": blocks},
        "data_copy_hint": "Prefer DataCopyPad when elements are not multiples of align_elements; avoid reading/writing out of bounds.",
        "scope": "Parameter arithmetic for planning only; verify against target SoC CANN DataCopyPad docs."
    }


def core_split_plan(total_elements, tile_elements, num_cores):
    total = int(total_elements)
    tile = int(tile_elements)
    cores = int(num_cores)
    if total <= 0 or tile <= 0 or cores <= 0:
        raise ValueError("total_elements, tile_elements, num_cores must be positive")
    chunks = int(math.ceil(total / float(tile)))
    active_cores = min(chunks, cores)
    base_per_core = chunks // cores
    rem = chunks % cores
    max_c = base_per_core + (1 if rem else 0)
    min_c = base_per_core if rem == 0 else base_per_core
    last_chunk = total - (chunks - 1) * tile
    return {"total_elements": total, "tile_elements": tile, "requested_cores": cores, "total_chunks": chunks, "active_cores": active_cores, "idle_cores": max(0, cores - active_cores), "chunks_per_core_min": min_c, "chunks_per_core_max": max_c, "last_chunk_elements": last_chunk, "tail_ratio": round(last_chunk / float(tile), 6), "note": "Static block-count split; physical AIV core count on target board must be checked separately."}


def _dispatch(name, args):
    if name == "ub_budget":
        return ub_budget(args.get("tile_elements"), args.get("dtype_bytes", 4), args.get("tensor_count", 3), args.get("ub_kb", 192), args.get("buffers", 2))
    if name == "align_tile":
        return align_values(args.get("n"), args.get("align", 32))
    if name == "copy_pad_params":
        return copy_pad_params(args.get("elements"), args.get("dtype_bytes", 4), args.get("align_bytes", 32))
    if name == "core_split_plan":
        return core_split_plan(args.get("total_elements"), args.get("tile_elements"), args.get("num_cores"))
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
                    "serverInfo": {"name": "ascend-ub-calc-mcp", "version": SERVER_VERSION},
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
