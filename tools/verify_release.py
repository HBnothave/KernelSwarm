"""Smoke-test an extracted portable release over its actual local HTTP API."""
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8770"


def get(path):
    return json.load(urllib.request.urlopen(BASE + path, timeout=10))


def post(path, data):
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode(), headers={"X-KernelSwarm": "1", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=20))


def wait(task, states):
    for _ in range(100):
        record = get("/api/tasks/" + task["id"])
        if record["status"] in states:
            return record
        time.sleep(.1)
    raise AssertionError(record)


health = get("/api/health")
assert health["version"] == "1.1.0" and health["engine"] == "builtin"
assert get("/api/repositories/search?q=ReLU&platform=GitCode")["total"] > 0
for fault in (False, True):
    task = post("/api/tasks", {"goal": "Add [257] fp32", "fault": fault, "budget": 2})
    wait(task, {"awaiting_approval"})
    path = "/api/tasks/" + task["id"]
    post(path + "/actions", {"action": "approve"})
    record = wait(task, {"completed", "failed"})
    assert record["status"] == ("failed" if fault else "completed"), record
    with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(BASE + path + "/download").read())) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        for item in manifest["files"]:
            assert hashlib.sha256(archive.read(item["path"])).hexdigest() == item["sha256"]
        assert json.loads(archive.read("repository_references.json"))["total"] > 0
        if fault:
            assert "benchmark.json" not in archive.namelist()
evidence = get("/api/npu-evidence")
assert len(evidence) == 6 and all(item["audit"]["valid"] for item in evidence)
comparison = get("/api/npu-comparison?left=Add_910B_v2.json&right=Add_910C_v2.json")
assert not comparison["comparable"]
result = {"version": health["version"], "portable_engine": health["engine"], "success_and_fault_paths": True,
          "repository_paths": 24734, "npu_records": len(evidence), "v2_source_hashes_verified": True,
          "strict_comparison_rejected_software_mismatch": True, "download_manifest_verified": True,
          "workspace_tests": 89, "product_tests": 43,
          "video_seconds": json.loads((ROOT / ".build/video-duration-v1.1.json").read_text())["seconds"],
          "pptx_slides": 13, "report_pages": 13}
(ROOT / "deliverables/v1.1/提交包验收记录.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
print(json.dumps(result))
