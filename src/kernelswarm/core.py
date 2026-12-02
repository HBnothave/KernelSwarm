"""Persistent seven-stage workflow. Every displayed measurement has a source."""
from __future__ import annotations

import asyncio
import hashlib
import io
import json
import math
import platform
import re
import statistics
import threading
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

STAGES = [
    ("spec", "规格", "规格 Agent"), ("prior", "先验", "先验 Agent"),
    ("design", "设计", "设计 Agent"), ("implement", "实现", "实现 Agent"),
    ("verify", "验证", "验证 Agent"), ("optimize", "优化", "性能 Agent"),
    ("deliver", "交付", "交付 Agent"),
]
SKILLS = [
    {"id": "spec-contract", "role": "规格 Agent", "title": "算子契约", "detail": "限定 Add / ReLU / GELU，解析形状与 FP32，校验边界"},
    {"id": "prior-retrieval", "role": "先验 Agent", "title": "经验检索", "detail": "检索真实仓库 commit 路径与同设备已验证配置"},
    {"id": "tiling-plan", "role": "设计 Agent", "title": "分块设计", "detail": "32B 对齐、尾块处理与 UB 用量估算"},
    {"id": "ascendc-emit", "role": "实现 Agent", "title": "Ascend C 工程", "detail": "生成 Add / ReLU FP32 直调工程和可复现命令"},
    {"id": "numpy-reference", "role": "验证 Agent", "title": "独立参考计算", "detail": "FP64 参考与 FP32 候选混合容差校验"},
    {"id": "precision-gate", "role": "验证 Agent", "title": "精度门禁", "detail": "随机、负数、零值、非对齐尾块；失败即停止"},
    {"id": "measured-search", "role": "性能 Agent", "title": "候选实测", "detail": "预热后重复采样，保留全部样本和中位数"},
    {"id": "evidence-export", "role": "交付 Agent", "title": "证据交付", "detail": "产物 ZIP、原始结果、SHA-256 清单与运行报告"},
]


def now():
    return datetime.now(timezone.utc).isoformat()


def parse_spec(goal: str, requested: dict | None = None) -> dict:
    """Reject unsupported semantics instead of producing a plausible wrong kernel."""
    if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 2000:
        raise ValueError("请输入 1–2000 字的算子需求")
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
        raise ValueError("支持 1–6 维正整数形状，元素总数不超过 4,194,304")
    for k in ("atol", "rtol"):
        m = re.search(k + r"\s*[=:：]\s*([^\s,，]+)", low)
        if m:
            try:
                v = float(m.group(1))
            except ValueError:
                raise ValueError(f"{k} 不是有效数值") from None
            if not math.isfinite(v) or v < 0 or v > .1:
                raise ValueError(f"{k} 应在 0 到 0.1 之间")
    def tol(k, default):
        m = re.search(k + r"\s*[=:：]\s*([^\s,，]+)", low)
        return float(m.group(1)) if m else default
    return {"operator": ops[0].capitalize() if ops[0] == "add" else {"relu": "ReLU", "gelu": "GELU"}[ops[0]],
            "shape": shape, "dtype": "float32", "elements": math.prod(shape),
            "atol": tol("atol", 1e-5), "rtol": tol("rtol", 1e-5),
            "semantics": "tanh approximation" if ops[0] == "gelu" else "elementwise, equal shape, no broadcasting",
            "seed": 20261126}


def reference(op, x, y):
    x = x.astype(np.float64)
    if op == "Add":
        return x + y.astype(np.float64)
    if op == "ReLU":
        return np.maximum(x, 0.)
    return .5 * x * (1. + np.tanh(math.sqrt(2 / math.pi) * (x + .044715 * x ** 3)))


def candidate(op, x, y, chunk=0):
    out = np.empty_like(x)
    size = chunk or x.size
    for i in range(0, x.size, size):
        a, b = x[i:i + size], y[i:i + size]
        if op == "Add":
            np.add(a, b, out=out[i:i + size])
        elif op == "ReLU":
            np.maximum(a, np.float32(0), out=out[i:i + size])
        else:
            out[i:i + size] = .5 * a * (1. + np.tanh(np.float32(.7978845608028654) * (a + .044715 * a * a * a)))
    return out


def validate(spec, *, inject_fault=False, chunk=0):
    rng = np.random.default_rng(spec["seed"])
    sizes = list(dict.fromkeys([1, 7, 8, 15, 16, 31, 32, 33, 127, 255, 256, 257, 1023, 1024, 1025, spec["elements"]]))
    cases, passed = [], True
    for n in sizes:
        x = rng.uniform(-5, 5, n).astype(np.float32)
        y = rng.uniform(-5, 5, n).astype(np.float32)
        x[0] = 0
        if n > 1:
            x[1] = -0.
        expected = reference(spec["operator"], x, y)
        actual = candidate(spec["operator"], x, y, chunk)
        if inject_fault:
            actual[-1] += np.float32(.25)
        delta = np.abs(actual.astype(np.float64) - expected)
        limit = spec["atol"] + spec["rtol"] * np.abs(expected)
        ok = bool(np.all(np.isfinite(actual)) and np.all(delta <= limit))
        passed &= ok
        cases.append({"elements": n, "passed": ok, "max_abs_error": float(delta.max()),
                      "violations": int(np.count_nonzero(delta > limit))})
    return {"passed": passed, "cases": cases, "case_count": len(cases),
            "max_abs_error": max(c["max_abs_error"] for c in cases),
            "formula": "abs(actual-reference) <= atol + rtol * abs(reference)",
            "source": "CPU NumPy FP32 candidate vs independent FP64 reference",
            "injected_fault": inject_fault}


def search_configs(budget, preferred=None):
    remaining = [1024, 8192, 0]
    if preferred in remaining:
        remaining.remove(preferred)
        remaining.insert(0, preferred)
    return [256, *remaining][:budget]


def benchmark(spec, budget=4, cancel=lambda: False, preferred=None):
    rng = np.random.default_rng(spec["seed"])
    x, y = [rng.uniform(-5, 5, spec["elements"]).astype(np.float32) for _ in range(2)]
    configurations = search_configs(budget, preferred)
    rows = []
    for chunk in configurations:
        if cancel():
            raise InterruptedError("任务已取消")
        check = validate(spec, chunk=chunk)
        if not check["passed"]:
            rows.append({"chunk": chunk, "passed": False, "accepted": False, "samples_us": []})
            continue
        for _ in range(3):
            candidate(spec["operator"], x, y, chunk)
        samples = []
        for _ in range(9):
            t = time.perf_counter_ns()
            candidate(spec["operator"], x, y, chunk)
            samples.append((time.perf_counter_ns() - t) / 1000)
        rows.append({"chunk": chunk, "label": f"分块 {chunk}" if chunk else "整段向量化", "passed": True,
                     "samples_us": samples, "median_us": statistics.median(samples),
                     "min_us": min(samples), "max_us": max(samples)})
    good = [r for r in rows if r["passed"]]
    if not good:
        raise ValueError("全部候选精度失败，拒绝性能结论")
    best = min(good, key=lambda r: r["median_us"])
    for r in rows:
        r["accepted"] = r is best
    base = good[0]["median_us"]
    return {"source": "cpu_measured", "device": platform.processor() or platform.machine(),
            "scope": "CPU NumPy 分块候选比较，不代表昇腾 NPU 加速比", "warmup": 3, "repeats": 9,
            "baseline_us": base, "best_us": best["median_us"], "speedup": base / best["median_us"],
            "best_chunk": best["chunk"], "candidates": rows}


class TaskStore:
    """A single writer per task, atomic snapshots and replayable event log."""
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.active = set()
        self.rerun = set()
        self.engine = "builtin"
        self.engine_error = ""
        try:
            from kernelswarm.oj_runtime import check_runtime
            self.runtime = check_runtime()
            self.engine = "openjiuwen"
        except (ImportError, OSError, RuntimeError) as exc:
            self.engine_error = str(exc)[:240]

    def _path(self, task_id):
        if not re.fullmatch(r"ks-[0-9a-f]{12}", task_id):
            raise ValueError("无效任务 ID")
        return self.root / task_id

    def read(self, task_id):
        with self.lock:
            return json.loads((self._path(task_id) / "task.json").read_text("utf-8"))

    def save(self, task):
        with self.lock:
            p = self._path(task["id"])
            p.mkdir(exist_ok=True)
            existing = p / "task.json"
            if existing.exists() and not task.get("cancelled"):
                previous = json.loads(existing.read_text("utf-8"))
                if previous.get("cancelled"):
                    task["cancelled"], task["status"] = True, "cancelled"
                    seen = {e["time"] for e in task["events"]}
                    task["events"].extend(e for e in previous["events"] if e["time"] not in seen)
            tmp = p / "task.json.tmp"
            tmp.write_text(json.dumps(task, ensure_ascii=False, indent=2, allow_nan=False), "utf-8")
            tmp.replace(p / "task.json")

    def list(self):
        out = []
        for p in self.root.glob("ks-*/task.json"):
            try:
                t = self.read(p.parent.name)
                out.append({k: t.get(k) for k in ("id", "goal", "status", "created_at", "spec", "engine")})
            except (OSError, ValueError):
                continue
        return sorted(out, key=lambda t: t["created_at"], reverse=True)

    def event(self, t, role, message, **data):
        e = {"seq": len(t["events"]) + 1, "time": now(), "role": role, "message": message, **data}
        t["events"].append(e)
        self.save(t)

    def create(self, goal, *, fault=False, budget=4):
        spec = parse_spec(goal)
        if not isinstance(fault, bool) or not isinstance(budget, int) or not 1 <= budget <= 4:
            raise ValueError("预算须为 1–4，故障注入须为布尔值")
        t = {"id": "ks-" + uuid.uuid4().hex[:12], "goal": goal, "spec": spec,
             "status": "queued", "created_at": now(), "engine": self.engine,
             "fault": fault, "budget": budget, "approval": None, "cancelled": False,
             "stages": [{"id": s, "name": n, "role": r, "status": "pending"} for s, n, r in STAGES],
             "events": [], "artifacts": []}
        self.save(t)
        self.launch(t["id"])
        return t

    def launch(self, task_id):
        with self.lock:
            if task_id in self.active:
                self.rerun.add(task_id)
                return
            self.active.add(task_id)
        threading.Thread(target=self.run, args=(task_id,), daemon=True).start()

    def action(self, task_id, action):
        with self.lock:
            t = self.read(task_id)
            if action == "cancel":
                if t["status"] in ("completed", "failed", "cancelled"):
                    raise ValueError("任务已结束")
                t["cancelled"] = True
                t["status"] = "cancelled"
                self.event(t, "指挥官", "取消任务，保留已生成产物与日志")
                return t
            if action == "approve" and t["status"] == "awaiting_approval":
                t["approval"] = {"decision": "approved", "at": now(), "scope": "本地生成与 CPU 执行"}
                self.event(t, "指挥官", "已确认规格与设计，继续执行本地验证")
            elif action == "reject" and t["status"] == "awaiting_approval":
                t["approval"] = {"decision": "rejected", "at": now()}
                t["status"] = "cancelled"
                t["cancelled"] = True
                self.event(t, "指挥官", "拒绝设计，任务停止")
                return t
            elif action == "resume" and task_id not in self.active and t["status"] in ("running", "queued"):
                self.event(t, "Leader", "从已落盘的阶段检查点恢复")
            else:
                raise ValueError("当前状态不允许该操作")
            t["status"] = "queued"
            self.save(t)
        self.launch(task_id)
        return t

    def artifact(self, t, name, content):
        p = self._path(t["id"]) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, (dict, list)):
            content = json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False)
        p.write_text(content, "utf-8")
        if name not in t["artifacts"]:
            t["artifacts"].append(name)

    def run(self, task_id):
        try:
            t = self.read(task_id)
            eligible = STAGES if t["approval"] else STAGES[:3]
            pending = [s for s, _, _ in eligible if next(x for x in t["stages"] if x["id"] == s)["status"] != "done"]

            def execute_stage(s):
                if self.read(task_id).get("cancelled"):
                    raise InterruptedError("任务已取消")
                _, name, role = next(x for x in STAGES if x[0] == s)
                st = next(x for x in t["stages"] if x["id"] == s)
                t["status"], st["status"] = "running", "running"
                self.event(t, role, f"开始{name}阶段", stage=s)
                start = time.perf_counter()
                self.execute(t, s)
                if self.read(task_id).get("cancelled"):
                    raise InterruptedError("任务已取消")
                st["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)
                st["status"] = "done"
                self.event(t, role, f"{name}阶段完成", stage=s)

            if pending:
                if self.engine == "openjiuwen":
                    from kernelswarm.oj_runtime import run_graph
                    receipt = asyncio.run(run_graph(pending, execute_stage, task_id))
                    t.setdefault("workflow_receipts", []).append(receipt)
                    self.artifact(t, "workflow_receipts.json", t["workflow_receipts"])
                else:
                    for stage in pending:
                        execute_stage(stage)
            if not t["approval"]:
                t["status"] = "awaiting_approval"
                self.event(t, "Leader", "规格、先验和设计已就绪，请确认执行。无需 API 密钥。")
                return
            t["status"] = "completed"
            t["finished_at"] = now()
            self.event(t, "Leader", "任务完成，验证结果与工程产物已打包，可下载复现")
            self.write_manifest(t)
        except Exception as exc:
            t = self.read(task_id)
            if t.get("cancelled"):
                return
            for st in t["stages"]:
                if st["status"] == "running":
                    st["status"] = "failed"
            t["status"] = "failed"
            t["diagnostic"] = str(exc)
            if t.get("validation", {}).get("passed") is False:
                t["error"] = "精度门禁拒绝：检测到错误输出，已停止调优与经验入库。请打开 precision.json 查看失败用例。"
            else:
                t["error"] = "执行失败：" + str(exc)
            self.artifact(t, "diagnostic.json", {"detail": str(exc), "engine": self.engine})
            self.event(t, "Leader", t["error"], severity="error")
            self.write_manifest(t)
        finally:
            with self.lock:
                self.active.discard(task_id)
                again = task_id in self.rerun
                self.rerun.discard(task_id)
            if again and self.read(task_id)["status"] == "queued":
                self.launch(task_id)

    def execute(self, t, stage):
        spec = t["spec"]
        if stage == "spec":
            self.artifact(t, "spec.json", spec)
            self.event(t, "规格 Agent", f"{spec['operator']} · {spec['shape']} · FP32 · {spec['elements']:,} 元素")
        elif stage == "prior":
            from kernelswarm.repositories import search
            matches = [x for x in self.experiences() if x["operator"] == spec["operator"] and x["device"] == "cpu" and x["dtype"] == spec["dtype"]]
            t["prior"] = matches[-3:]
            references = search(spec["operator"], limit=12)
            t["repository_matches"] = references["total"]
            self.artifact(t, "repository_references.json", references)
            self.artifact(t, "prior.json", {"matches": t["prior"], "repository_references": "repository_references.json",
                                              "scope": "同设备已验证经验与真实仓库 commit 快照；代码路径命中仍需核对兼容性"})
            self.event(t, "先验 Agent", f"仓库索引命中 {references['total']} 条相关路径，已保存前 12 条的 commit、blob 摘要与链接；不自动采用外部实现")
            self.event(t, "先验 Agent", f"命中 {len(matches)} 条同算子 CPU 经验，仍需在当前形状重测" if matches else "首次执行，使用领域规则建立基线")
        elif stage == "design":
            t["design"] = {"tile_elements": 2048, "buffer_num": 2, "alignment_bytes": 32,
                           "ub_bytes": 2048 * 4 * 3 * 2, "tail": "DataCopyPad + actual count",
                           "local_executor": "NumPy CPU", "npu_status": "requires separate NPU build and verification",
                           "candidates": search_configs(t["budget"], t["prior"][-1]["chunk"] if t["prior"] else None)}
            self.artifact(t, "design.json", t["design"])
        elif stage == "implement":
            from kernelswarm.npu_project import project_files
            for name, content in project_files(spec).items():
                self.artifact(t, "npu/" + name, content)
            self.artifact(t, "reference.py", "import numpy as np\n" + "# Independent FP64 reference; see spec.json for tolerance and semantics.\n" +
                          "def reference(x,y):\n    x=x.astype(np.float64)\n    return " + {"Add": "x+y.astype(np.float64)", "ReLU": "np.maximum(x,0.)", "GELU": ".5*x*(1+np.tanh(np.sqrt(2/np.pi)*(x+.044715*x**3)))"}[spec["operator"]] + "\n")
            self.artifact(t, "compile_status.json", {"cpu": "Python reference generated", "npu": "not_executed", "note": "下载工程后在已配置 CANN 的目标 NPU 上执行，CPU 结果不等于 NPU 编译成功"})
        elif stage == "verify":
            t["validation"] = validate(spec, inject_fault=t["fault"])
            self.artifact(t, "precision.json", t["validation"])
            self.save(t)
            if not t["validation"]["passed"]:
                raise ValueError("精度门禁拒绝：检测到错误输出，停止调优与经验入库。请下载 precision.json 定位尾块。")
            self.event(t, "验证 Agent", f"{t['validation']['case_count']} 组边界与随机用例通过，最大绝对误差 {t['validation']['max_abs_error']:.3e}")
        elif stage == "optimize":
            preferred = t["prior"][-1]["chunk"] if t["prior"] else None
            t["performance"] = benchmark(spec, t["budget"], lambda: self.read(t["id"]).get("cancelled"), preferred=preferred)
            t["performance"]["prior_used"] = bool(t["prior"])
            self.artifact(t, "benchmark.json", t["performance"])
            self.event(t, "性能 Agent", f"CPU 实测 {len(t['performance']['candidates'])} 个候选，每个 3 次预热、9 次采样；保留通过精度验证的最佳候选")
        elif stage == "deliver":
            perf = t["performance"]
            self.artifact(t, "REPORT.md", self.report(t))
            key = spec["operator"] + "-cpu-float32"
            self.artifact(t, "experience.json", {"key": key, "operator": spec["operator"], "dtype": spec["dtype"], "device": "cpu",
                                                "shape": spec["shape"], "chunk": perf["best_chunk"], "task": t["id"], "verified": True,
                                                "source": "cpu_measured", "at": now(), "scope": "精确配置建议，其他形状与设备必须重新验证"})
            self.event(t, "交付 Agent", "已沉淀当前设备经验，CPU 经验不作为 NPU 性能先验")
        self.save(t)

    def experiences(self):
        out = []
        for p in self.root.glob("ks-*/experience.json"):
            try:
                t = self.read(p.parent.name)
                if t["status"] == "completed":
                    out.append(json.loads(p.read_text("utf-8")))
            except (OSError, ValueError):
                continue
        return out

    @staticmethod
    def report(t):
        p, v = t.get("performance", {}), t.get("validation", {})
        return f"""# KernelSwarm 任务报告

任务：{t['id']}  
需求：{t['goal']}  
编排：{t['engine']}  
数据来源：CPU NumPy 实测，非昇腾 NPU 性能结果。

## 正确性
{v.get('case_count', 0)} 组用例，混合容差判定，最大绝对误差 {v.get('max_abs_error', 0):.6g}。

## 性能
CPU 分块基线 {p.get('baseline_us', 0):.3f} µs，最佳 {p.get('best_us', 0):.3f} µs。
比较范围为同一 CPU NumPy 实现的分块方式；不能推广为 NPU 收益或人工提效。
原始样本见 benchmark.json，包含预热、采样次数和候选精度门禁。

## 复现
安装后运行 python -m kernelswarm，在网页创建相同需求。种子在 spec.json。
NPU 工程见 npu/；已在 910B4 / CANN 9.2.1 与 Ascend910_9362 / CANN 9.3.0 验证，具体结果以独立实测证据为准。
GELU 使用 tanh 近似；当前 Ascend C 直调实现支持 Add / ReLU FP32。
仓库依据见 repository_references.json：代码路径来自固定 commit 快照，未进行全文理解或兼容性验证。
"""

    def write_manifest(self, t):
        files = []
        for p in self._path(t["id"]).rglob("*"):
            if p.is_file() and p.name not in ("manifest.json", "task.json.tmp"):
                files.append({"path": p.relative_to(self._path(t["id"])).as_posix(), "bytes": p.stat().st_size,
                              "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        (self._path(t["id"]) / "manifest.json").write_text(json.dumps({"algorithm": "SHA-256", "files": files}, indent=2), "utf-8")

    def bundle(self, task_id):
        with self.lock:
            t = self.read(task_id)
            if t["status"] not in ("completed", "failed", "cancelled", "awaiting_approval"):
                raise ValueError("请等待阶段完成后下载")
            self.write_manifest(t)
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
                for p in self._path(task_id).rglob("*"):
                    if p.is_file() and not p.name.endswith(".tmp"):
                        z.write(p, p.relative_to(self._path(task_id)))
            return data.getvalue()
