#!/usr/bin/env python3
"""ascend-op-spec: turn a one-line operator request into a validated spec JSON."""
import argparse
import json
import math
import re
import sys


def parse_spec(goal: str) -> dict:
    """Reject unsupported semantics instead of returning a plausible wrong spec."""
    if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 2000:
        raise ValueError("请输入 1-2000 字的算子需求")
    low = goal.lower()
    ops = [name for name in ("add", "relu", "gelu") if re.search(r"\b" + name + r"\b", low)]
    if "相加" in goal or "加法" in goal:
        ops.append("add")
    ops = list(dict.fromkeys(ops))
    if len(ops) != 1:
        raise ValueError("本原型支持单个 Add / ReLU / GELU，请明确选择一种算子")
    if re.search(r"\b(fp16|float16|bf16|bfloat16|int\d+)\b", low):
        raise ValueError("当前可执行契约为 FP32，请将数据类型设为 fp32")
    if re.search(r"broadcast|广播|融合|fuse|softmax|matmul|reduce|梯度|backward|\b(mul|sub|div|sum|mean)\b", low):
        raise ValueError("当前不支持广播、融合、归约或反向语义，请使用等形状逐元素算子")
    match = re.search(r"\[([^\]]+)\]", goal)
    if match:
        raw = match.group(1)
        if not re.fullmatch(r"\s*\d+\s*(?:,\s*\d+\s*)*", raw):
            raise ValueError("形状须由正整数构成，例如 [8,1024]")
        shape = [int(s.strip()) for s in raw.split(",")]
    else:
        match = re.search(r"\b\d+(?:\s*[x×]\s*\d+)+", low)
        if not match:
            raise ValueError("请提供张量形状，例如 [8,1024]")
        shape = [int(n) for n in re.split(r"\s*[x×]\s*", match.group())]
    if len(shape) > 6 or any(n <= 0 for n in shape) or math.prod(shape) > 4_194_304:
        raise ValueError("支持 1-6 维正整数形状，元素总数不超过 4,194,304")

    def tol(k, default):
        m = re.search(k + r"\s*[=:：]\s*([^\s,，]+)", low)
        if not m:
            return default
        try:
            v = float(m.group(1))
        except ValueError:
            raise ValueError(f"{k} 不是有效数值") from None
        if not math.isfinite(v) or v < 0 or v > .1:
            raise ValueError(f"{k} 应在 0 到 0.1 之间")
        return v

    op = {"add": "Add", "relu": "ReLU", "gelu": "GELU"}[ops[0]]
    return {"operator": op, "shape": shape, "dtype": "float32", "elements": math.prod(shape),
            "atol": tol("atol", 1e-5), "rtol": tol("rtol", 1e-5),
            "semantics": "tanh approximation" if op == "GELU" else "elementwise, equal shape, no broadcasting",
            "seed": 20261126}


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate an operator request and emit a spec JSON.")
    p.add_argument("goal", nargs="?", help="自然语言需求，例如：实现一个 Add 算子，输入 [8,1024] fp32")
    args = p.parse_args(argv)
    if not args.goal:
        p.error("请提供需求文本")
    try:
        spec = parse_spec(args.goal)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(spec, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
