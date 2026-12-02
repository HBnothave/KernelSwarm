import io
import json
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pytest

from kernelswarm.core import TaskStore, parse_spec, validate
from kernelswarm.server import make_server


def wait(store, tid, statuses, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        t = store.read(tid)
        if t["status"] in statuses:
            return t
        time.sleep(.02)
    raise AssertionError(store.read(tid))


@pytest.fixture
def store(tmp_path):
    s = TaskStore(tmp_path)
    s.engine = "builtin"
    return s


@pytest.mark.parametrize("goal", [
    "Matmul [8,8] fp32", "Add Mul [8] fp32", "Add [0,1] fp32", "Add [-1,8] fp32",
    "Add [99999999] fp32", "Add [8] fp16", "Add 广播 [8] fp32", "Add [8] fp32 atol=nan",
    "Add [8] fp32 rtol=-1", "Add [1.5] fp32", "Add fp32", "GELU 融合 [8] fp32",
])
def test_unsupported_contract_rejected(goal):
    with pytest.raises(ValueError):
        parse_spec(goal)


@pytest.mark.parametrize("op", ["Add", "ReLU", "GELU"])
def test_real_precision_cases_and_fault_detection(op):
    spec = parse_spec(f"{op} [17,33] fp32")
    good = validate(spec)
    assert good["passed"] and len(good["cases"]) >= 15
    assert not validate(spec, inject_fault=True)["passed"]


def test_approval_and_failure_gate_prevent_tuning_and_memory(store):
    t = store.create("Add [257] fp32", fault=True)
    t = wait(store, t["id"], {"awaiting_approval"})
    assert not any(p.startswith("npu/") for p in t["artifacts"])
    store.action(t["id"], "approve")
    t = wait(store, t["id"], {"failed"})
    assert not t["validation"]["passed"]
    assert "benchmark.json" not in t["artifacts"]
    assert not store.experiences()
    archive = zipfile.ZipFile(io.BytesIO(store.bundle(t["id"])))
    assert "precision.json" in archive.namelist()


def test_success_bundle_and_device_scoped_experience(store):
    t = store.create("ReLU [8,1024] fp32")
    wait(store, t["id"], {"awaiting_approval"})
    store.action(t["id"], "approve")
    t = wait(store, t["id"], {"completed", "failed"})
    assert t["status"] == "completed", t.get("error")
    assert t["repository_matches"] > 0
    refs = json.loads((store._path(t["id"]) / "repository_references.json").read_text("utf-8"))
    assert all(r["commit"] in r["url"] for r in refs["results"])
    assert all(s["status"] == "done" for s in t["stages"])
    assert all(len(c["samples_us"]) == 9 for c in t["performance"]["candidates"])
    assert t["performance"]["best_us"] > 0
    assert store.experiences()[0]["device"] == "cpu"
    archive = zipfile.ZipFile(io.BytesIO(store.bundle(t["id"])))
    manifest = json.loads(archive.read("manifest.json"))
    import hashlib
    for f in manifest["files"]:
        assert hashlib.sha256(archive.read(f["path"])).hexdigest() == f["sha256"]
    second = store.create("ReLU [37] fp32")
    second = wait(store, second["id"], {"awaiting_approval"})
    assert len(second["prior"]) == 1
    store.action(second["id"], "reject")
    assert store.read(second["id"])["status"] == "cancelled"


def test_multiple_tasks_do_not_overwrite_each_other(store):
    tasks = [store.create(f"{op} [1025] fp32") for op in ["Add", "ReLU", "GELU"]]
    for t in tasks:
        wait(store, t["id"], {"awaiting_approval"})
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda t: store.action(t["id"], "approve"), tasks))
    for t in tasks:
        done = wait(store, t["id"], {"completed", "failed"})
        assert done["status"] == "completed", done.get("error")
        assert done["goal"] == t["goal"]


def test_cancelled_state_survives_stale_writer(store):
    t = store.create("Add [1024] fp32")
    t = wait(store, t["id"], {"awaiting_approval"})
    store.action(t["id"], "cancel")
    t["status"] = "completed"
    store.save(t)
    assert store.read(t["id"])["status"] == "cancelled"
    assert store.read(t["id"])["cancelled"]


def test_restart_reads_prior_checkpoint_and_requires_approval(store):
    t = store.create("Add [257] fp32")
    t = wait(store, t["id"], {"awaiting_approval"})
    fresh = TaskStore(store.root)
    fresh.engine = "builtin"
    assert fresh.read(t["id"])["stages"][:3] == t["stages"][:3]
    fresh.action(t["id"], "approve")
    t = wait(fresh, t["id"], {"completed", "failed"})
    assert t["status"] == "completed", t.get("error")
    assert len([e for e in t["events"] if e["message"] == "开始规格阶段"]) == 1


def test_gelu_does_not_export_a_mislabelled_add_kernel():
    from kernelswarm.npu_project import project_files
    files = project_files(parse_spec("GELU [8] fp32"))
    assert "kernel.asc" not in files and "main.asc" not in files
    relu = project_files(parse_spec("ReLU [17,33] fp32"))
    assert "default='ReLU'" in relu["run_npu.py"]
    assert "default=561" in relu["run_npu.py"]
    assert "--operator ReLU" in relu["README.md"]


def test_http_security_errors_and_download(store):
    import threading
    import urllib.request
    from urllib.error import HTTPError
    server = make_server(store, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        assert json.load(urllib.request.urlopen(base + "/api/health"))["execution"] == "cpu_measured"
        req = urllib.request.Request(base + "/api/tasks", data=b'{"goal":"Add [8] fp32"}', headers={"Content-Type": "application/json", "Origin": "https://other.test", "X-KernelSwarm": "1"})
        with pytest.raises(HTTPError) as exc:
            urllib.request.urlopen(req)
        assert exc.value.code == 403
        with pytest.raises(HTTPError) as exc:
            urllib.request.urlopen(base + "/../pyproject.toml")
        assert exc.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
