"""Check internal consistency of recorded evidence, without claiming remote attestation."""
from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
from pathlib import Path


def device_identity(report):
    env = report.get("environment", {})
    soc = env.get("soc_name", "")
    smi = env.get("npu_smi", {}).get("stdout", "")
    models = sorted(set(re.findall(r"\b(?:910[B-C][A-Za-z0-9_-]*|Ascend910_93[A-Za-z0-9_-]*)\b", soc + " " + smi, re.I)))
    # A shared host can expose several models. Never select one arbitrarily.
    family = "910C" if re.search(r"910C|910_93", soc, re.I) else "910B" if re.search(r"910B", soc, re.I) else "unknown"
    if family == "unknown" and models and all(re.match(r"910B", x, re.I) for x in models):
        family = "910B"
    return {"family": family, "model": soc or (models[0] if len(models) == 1 else "未定位逻辑设备"),
            "method": "runtime SoC" if soc else "历史 npu-smi 输出；未绑定逻辑设备", "models_in_smi": models}


def _audit(report):
    errors = []
    if not isinstance(report, dict):
        return {"valid": False, "errors": ["证据必须为 JSON 对象"]}
    if report.get("schema") not in ("kernelswarm-npu-v1", "kernelswarm-npu-v2") or report.get("source") != "npu_measured":
        errors.append("不是受支持的 NPU 实测证据")
    if report.get("operator") not in ("Add", "ReLU") or report.get("dtype") != "float32":
        errors.append("不支持的算子或数据类型")
    shape = report.get("shape", [])
    if not shape or len(shape) > 6 or any(type(x) is not int or x <= 0 for x in shape) or math.prod(shape) > 4194304:
        errors.append("形状非法")
    if report.get("passed") is not True:
        errors.append("上板记录未通过")
    measurement = report.get("measurement", {})
    if any(measurement.get(k) != v for k, v in (("timer", "aclrtEventElapsedTime"), ("warmup", 5), ("samples", 9), ("launches_per_sample", 20))):
        errors.append("计时协议缺失或不受支持")
    builds = report.get("build", [])
    if len(builds) < 2 or any(b.get("returncode") != 0 for b in builds):
        errors.append("编译日志缺失或编译失败")
    cases = report.get("cases", [])
    if len(cases) < 15 or any(c.get("passed") is not True or c.get("execution", {}).get("returncode") != 0 for c in cases):
        errors.append("边界回归不完整或失败")
    candidates = report.get("candidates", [])
    if len(candidates) < 2:
        errors.append("候选记录不足")
    for c in candidates:
        samples = c.get("samples_us", [])
        if c.get("passed") is not True:
            continue
        if c.get("execution", {}).get("returncode") != 0 or c.get("elements") != math.prod(shape):
            errors.append("候选执行失败或规模与规格不同")
        if (len(samples) != 9 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0 for x in samples)):
            errors.append("候选计时样本不完整或非法")
        elif not math.isclose(statistics.median(samples), c.get("median_us", -1), rel_tol=1e-6):
            errors.append("中位数与原始样本不一致")
    good = [c for c in candidates if c.get("passed") is True and isinstance(c.get("median_us"), (int, float))]
    if good and len(candidates) > 1:
        best = min(good, key=lambda c: c["median_us"])
        baseline = candidates[1]
        if baseline.get("passed") is not True:
            errors.append("基线未通过验证")
        for key, expected in (("best_us", best["median_us"]), ("baseline_us", baseline.get("median_us", -1))):
            value = report.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not math.isclose(value, expected, rel_tol=1e-6):
                errors.append(key + " 与候选记录不一致")
        a, b = report.get("baseline_us"), report.get("best_us")
        if isinstance(a, (float, int)) and isinstance(b, (float, int)) and b > 0:
            speed = report.get("speedup")
            if not isinstance(speed, (float, int)) or not math.isclose(speed, a / b, rel_tol=1e-6):
                errors.append("加速比计算不一致")
    sources = {s.get("path"): s.get("sha256", "") for s in report.get("sources", [])}
    if any(not re.fullmatch(r"[0-9a-f]{64}", sources.get(p, "")) for p in ("kernel.asc", "main.asc", "CMakeLists.txt", "run_npu.py")):
        errors.append("缺少四个源文件的 SHA-256")
    if report.get("schema") == "kernelswarm-npu-v2":
        workload = report.get("workload", {})
        if workload.get("same_inputs_per_candidate") is not True or not report.get("environment", {}).get("soc_name"):
            errors.append("v2 缺少固定输入声明或运行时设备身份")
        if len(cases) < 30:
            errors.append("v2 需要至少 30 组边界回归")
        if len({c.get("elements") for c in cases}) < 30:
            errors.append("v2 边界规模不足 30 个，重复用例不能充数")
        digests = {c.get("input_sha256") for c in candidates}
        if len(digests) != 1 or any(not isinstance(x, str) or not re.fullmatch(r"[0-9a-f]{64}", x) for x in digests):
            errors.append("候选输入摘要缺失或不一致")
        soc = report.get("environment", {}).get("soc_name")
        if any(c.get("soc_name") != soc for c in candidates if c.get("passed")):
            errors.append("候选逻辑设备身份不一致")
    return {"valid": not errors, "errors": errors, "device": device_identity(report),
            "trust": "检查记录内部一致性；哈希与日志不构成设备可信认证，提交前应复现"}


def audit(report):
    try:
        return _audit(report)
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError):
        return {"valid": False, "errors": ["证据字段类型或数值非法"], "device": {"family": "unknown", "model": "未知"}}


def import_report(root, report):
    result = audit(report)
    if not result["valid"]:
        raise ValueError("；".join(result["errors"]))
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    dest = Path(root)
    dest.mkdir(parents=True, exist_ok=True)
    p = dest / ("import-" + digest + ".json")
    # Identical evidence imports are idempotent; existing files are never replaced.
    try:
        with p.open("xb") as f:
            f.write(data)
    except FileExistsError:
        if p.read_bytes() != data:
            raise ValueError("已有证据文件内容冲突")
    return {"file": p.name, "sha256": digest, "audit": result}


def summary(root):
    out = []
    for p in sorted(Path(root).glob("*.json")):
        try:
            raw = json.loads(p.read_text("utf-8"))
            if raw.get("schema") not in ("kernelswarm-npu-v1", "kernelswarm-npu-v2"):
                continue
            out.append({"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "report": raw, "audit": audit(raw)})
        except (ValueError, OSError, AttributeError, TypeError, KeyError):
            continue
    return out


def compare(left, right):
    """A software-stack difference prevents attribution of a difference to the chip."""
    reasons = []
    if not audit(left)["valid"] or not audit(right)["valid"]:
        reasons.append("存在未通过一致性检查的记录")
        return {"comparable": False, "reasons": reasons, "rows": []}
    if left.get("schema") != "kernelswarm-npu-v2" or right.get("schema") != "kernelswarm-npu-v2":
        reasons.append("旧版记录缺少每个候选的固定输入凭证；请用 v2 工程重新采集")
    for k in ("operator", "dtype", "shape", "measurement", "workload"):
        if left.get(k) != right.get(k) or not left.get(k):
            reasons.append(k + " 不一致或缺失")
    hashes = lambda r: {s["path"]: s["sha256"] for s in r.get("sources", [])}
    if hashes(left) != hashes(right):
        reasons.append("源码版本不一致")
    for k in ("cann_home", "compiler"):
        if left.get("environment", {}).get(k) != right.get("environment", {}).get(k):
            reasons.append("软件环境 " + k + " 不一致")
    for report in (left, right):
        if device_identity(report)["family"] == "unknown":
            reasons.append("逻辑设备身份未确认")
    def signature(r):
        return [(c.get("tile"), c.get("cores"), c.get("buffers"), c.get("input_sha256")) for c in r.get("candidates", [])]
    if signature(left) != signature(right):
        reasons.append("候选配置或输入摘要不同")
    rows = []
    if not reasons:
        for a, b in zip(left["candidates"], right["candidates"]):
            if a.get("passed") is True and b.get("passed") is True:
                rows.append({"tile": a["tile"], "cores": a["cores"], "buffers": a["buffers"],
                             "left_us": a["median_us"], "right_us": b["median_us"], "left_over_right": a["median_us"] / b["median_us"]})
    return {"comparable": not reasons, "reasons": sorted(set(reasons)), "rows": rows,
            "scope": "相同源码、输入、候选、计时及软件栈条件下的实测比较；共享负载等环境因素仍可影响结果"}


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Audit a KernelSwarm NPU evidence JSON (and optionally compare two).")
    p.add_argument("report", help="证据 JSON 路径")
    p.add_argument("--compare", metavar="OTHER", help="与另一份证据做可比性检查")
    args = p.parse_args(argv)
    left = json.loads(open(args.report, encoding="utf-8").read())
    if args.compare:
        right = json.loads(open(args.compare, encoding="utf-8").read())
        print(json.dumps(compare(left, right), ensure_ascii=False, indent=2))
        return 0
    result = audit(left)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    raise SystemExit(main())
