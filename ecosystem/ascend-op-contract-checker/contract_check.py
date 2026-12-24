#!/usr/bin/env python3
"""常见向量算子契约核对 Skill - self-contained CLI helper (pure Python standard library)."""
import argparse
import json
import sys


CONTRACTS = {
    "add": {"op": "Add", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["等形状逐元素相加最稳妥；广播需单独实现维度对齐与步长逻辑"],
            "ref_hint": "CANN samples / ops-nn elementwise add"},
    "sub": {"op": "Sub", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["不满足交换律：实现时保持 x - y 操作数顺序"],
            "ref_hint": "CANN elementwise sub"},
    "mul": {"op": "Mul", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["大数值相乘注意溢出，建议同时覆盖小量级与边界量级用例"],
            "ref_hint": "CANN elementwise mul"},
    "div": {"op": "Div", "arity": 2, "dtypes": ["fp32", "fp16"], "supports_broadcast": True,
            "notes": ["除数接近 0 时误差放大；精度测试需显式排除或单独标注零除策略"],
            "ref_hint": "CANN elementwise div"},
    "relu": {"op": "ReLU", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["x < 0 输出 0；测试需覆盖负值、0 附近和正值"],
             "ref_hint": "CANN activation relu"},
    "gelu": {"op": "GELU", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["需先确认精确 erf 版还是 tanh 近似版语义，两者差异远大于 fp32 容差"],
             "ref_hint": "CANN activation gelu"},
    "sigmoid": {"op": "Sigmoid", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
                "notes": ["极负输入 exp 可能下溢、极正输入易饱和，需覆盖 -20/-1/0/1/20 边界值"],
                "ref_hint": "CANN activation sigmoid"},
    "tanh": {"op": "Tanh", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["大绝对值趋于 ±1；分块裁剪过宽会导致大输入误差"],
             "ref_hint": "CANN activation tanh"},
    "abs": {"op": "Abs", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
            "notes": ["覆盖正负对称值与最小正规格化数附近值"],
            "ref_hint": "CANN elementwise abs"},
    "sqrt": {"op": "Sqrt", "arity": 1, "dtypes": ["fp32", "fp16"], "supports_broadcast": False,
             "notes": ["实数域要求 x >= 0；若测试允许 x < 0 需提前约定 NaN 处理策略"],
             "ref_hint": "CANN elementwise sqrt"}
}

def get_contract(op):
    k = str(op).strip().lower()
    if k not in CONTRACTS:
        raise ValueError("unsupported operator key; choose from: " + ", ".join(sorted(CONTRACTS)))
    d = dict(CONTRACTS[k])
    d["key"] = k
    return d

def validate_contract(op, dtype="fp32", broadcast=False, allow_zero_divisor=False):
    c = get_contract(op)
    dt = str(dtype).strip().lower()
    reasons = []
    ok = True
    if dt not in c["dtypes"]:
        ok = False
        reasons.append(f"dtype {dt} not in reference contract dtypes {c['dtypes']}")
    if broadcast and (c["arity"] == 1 or not c["supports_broadcast"]):
        ok = False
        reasons.append(f"{c['op']} reference contract does not include broadcast (unary op or restricted scope)")
    if broadcast and c["supports_broadcast"] and c["arity"] == 2:
        reasons.append("Broadcast requested: KernelSwarm elementwise baseline scope excludes broadcast; implement explicit broadcast-aware tiling instead.")
    if c["key"] == "div" and not allow_zero_divisor:
        reasons.append("Div test generator must exclude divisor near zero unless zero-division policy is explicitly specified.")
    return {"operator": c["op"], "contract_consistent": ok, "reasons": reasons, "contract": c}


def run_main(argv=None):
    p = argparse.ArgumentParser(description='常见向量算子契约核对 Skill')
    p.add_argument("--op", default="", help="add/sub/mul/div/relu/gelu/sigmoid/tanh/abs/sqrt")
    p.add_argument("--dtype", default="fp32")
    p.add_argument("--broadcast", default="false", choices=["true", "false"])
    p.add_argument("--allow-zero-divisor", default="false", choices=["true", "false"])
    p.add_argument("--list", action="store_true", help="list all supported operator keys")
    a = p.parse_args(argv)
    try:
        pass
        result = ({"operators": sorted(CONTRACTS.keys()), "count": len(CONTRACTS)} if a.list else validate_contract(a.op, a.dtype, a.broadcast == "true", a.allow_zero_divisor == "true"))
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(run_main())
