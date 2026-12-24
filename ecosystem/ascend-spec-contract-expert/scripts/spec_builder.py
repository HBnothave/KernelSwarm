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


import argparse
import json
import sys

EXTRA_CASES = {
    "div": {"values": [1.0, -1.0, 1e-30, 1e30, 0.0], "warning": "denominator zero policy must be explicitly defined (inf/nan vs throw)"},
    "sqrt": {"values": [0.0, 1e-38, 1e38, -0.5], "warning": "negative input policy (nan vs clamp) must be explicitly defined"},
    "gelu": {"values": [-100.0, -10.0, 0.0, 10.0, 100.0], "warning": "check large magnitude tail behavior and tanh approximation accuracy"},
    "sigmoid": {"values": [-100.0, -20.0, 0.0, 20.0, 100.0], "warning": "avoid overflow in exp(-x) for large negative x"},
}

def build_spec(op, dtype, broadcast, allow_zero_divisor):
    v = validate_contract(op, dtype, broadcast, allow_zero_divisor)
    bases = [1, 7, 8, 9, 15, 16, 31, 32, 33, 63, 64, 65, 255, 256, 257, 1023, 1024, 1025, 4095, 4096, 8191]
    shapes_1d = [[n] for n in bases]
    shapes_2d = [[1, n] for n in bases[:12]] + [[4, 255], [4, 257], [16, 1023]]
    val_cases = EXTRA_CASES.get(op, {"values": [-3.5, -1.0, -0.0, 0.0, 1.0, 3.5], "warning": "include FP16 overflow boundary if dtype includes fp16"})
    return {"contract_check": v, "test_shapes": {"1d": shapes_1d, "2d": shapes_2d}, "special_values": val_cases, "dtype_coverage_note": "Always validate all declared dtypes against FP64 reference on target board."}

def main():
    p = argparse.ArgumentParser(description="Build operator contract validation and boundary test matrix.")
    p.add_argument("--op", default="add")
    p.add_argument("--dtype", default="fp32")
    p.add_argument("--broadcast", default="false")
    p.add_argument("--allow-zero-divisor", default="false")
    a = p.parse_args()
    try:
        out = build_spec(a.op, a.dtype, a.broadcast.lower() == "true", a.allow_zero_divisor.lower() == "true")
        print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

if __name__ == "__main__":
    sys.exit(main())
