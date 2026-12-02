import copy
import json
from pathlib import Path

import pytest

from kernelswarm.repositories import load_index, search
from kernelswarm.evidence import audit, compare, device_identity, import_report

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "evidence/npu").is_dir())


def recorded():
    return json.loads((ROOT / "evidence/npu/Add_910B.json").read_text("utf-8"))


def test_real_repository_snapshots_cover_three_platforms():
    index = load_index()
    assert len(index["repositories"]) == 8
    assert {r["platform"] for r in index["repositories"]} == {"GitCode", "GitHub", "Gitee"}
    assert all(len(r["commit"]) == 40 and r["indexed_paths"] > 0 for r in index["repositories"])
    for op in ("Add", "ReLU", "GELU"):
        result = search(op)
        assert result["total"] > 10
        assert all(r["commit"] in r["url"] and r["blob_sha"] for r in result["results"])


def test_exact_operator_tokens_no_wrong_semantics():
    index = {"repositories": [{"id": "r", "platform": "GitHub", "owner": "Ascend", "name": "samples", "url": "https://github.com/Ascend/samples", "commit": "a"*40, "indexed_at": "2026-11-26"}],
             "entries": [{"repo": "r", "path": p, "blob_sha": "b"*40} for p in ("activation/relu/README.md", "activation/gelu/README.md", "math/addmm/kernel.cpp", "math/add/kernel.cpp")]}
    assert search("ReLU", index=index)["total"] == 1
    assert search("Add", index=index)["total"] == 1
    assert search("Add", "Gitee", index=index)["total"] == 0
    assert search("missing", index=index)["total"] == 0
    with pytest.raises(ValueError):
        search("Add", "https://localhost")


def test_old_npu_record_stays_readable_but_not_cross_comparable():
    r = recorded()
    assert audit(r)["valid"]
    assert device_identity(r)["family"] == "910B"
    assert not compare(r, r)["comparable"]
    assert any("v2" in x for x in compare(r, r)["reasons"])


@pytest.mark.parametrize("change", ["median", "speedup", "sample", "build", "boundary", "hash", "shape", "source"])
def test_contradictory_evidence_rejected(change):
    r = recorded()
    if change == "median": r["candidates"][1]["median_us"] *= 2
    elif change == "speedup": r["speedup"] = 999
    elif change == "sample": r["candidates"][0]["samples_us"][0] = float("nan")
    elif change == "build": r["build"][0]["returncode"] = 1
    elif change == "boundary": r["cases"][0]["passed"] = False
    elif change == "hash": r["sources"] = []
    elif change == "shape": r["shape"] = [-1]
    elif change == "source": r["source"] = "cpu_measured"
    assert not audit(r)["valid"]


@pytest.mark.parametrize("data", [None, [], {}, {"schema":"kernelswarm-npu-v2", "environment":[]}, {"shape":"oops"}])
def test_malformed_import_is_cleanly_rejected(tmp_path, data):
    with pytest.raises(ValueError):
        import_report(tmp_path, data)


def test_import_is_content_addressed_and_idempotent(tmp_path):
    r = recorded()
    a = import_report(tmp_path, r)
    assert import_report(tmp_path, r)["sha256"] == a["sha256"]
    assert len(list(tmp_path.glob("*.json"))) == 1
    assert json.loads((tmp_path / a["file"]).read_text("utf-8")) == r


def test_comparison_rejects_software_and_input_mismatch():
    r = recorded()
    r["schema"] = "kernelswarm-npu-v2"
    r["environment"]["soc_name"] = "Ascend910B4"
    r["workload"] = {"same_inputs_per_candidate": True, "seed": 20261126}
    r["cases"] = [{**r["cases"][0], "elements": n} for n in range(1, 31)]
    for c in r["candidates"]:
        c.update(input_sha256="a"*64, soc_name="Ascend910B4")
    assert audit(r)["valid"]
    assert compare(r, copy.deepcopy(r))["comparable"]
    other = copy.deepcopy(r)
    other["environment"]["soc_name"] = "Ascend910_9391"
    for c in other["candidates"]: c["soc_name"] = "Ascend910_9391"
    assert compare(r, other)["comparable"]
    other["environment"]["cann_home"] = "another-version"
    assert not compare(r, other)["comparable"]
    other = copy.deepcopy(r)
    other["candidates"][0]["input_sha256"] = "b"*64
    assert not audit(other)["valid"]


def test_v2_real_evidence_matches_source_bytes_and_distinct_edges():
    import hashlib
    for p in (ROOT / "evidence/npu").glob("*_v2.json"):
        r = json.loads(p.read_text("utf-8"))
        assert audit(r)["valid"], audit(r)
        assert len({c["elements"] for c in r["cases"]}) == 30
        for s in r["sources"]:
            assert hashlib.sha256((ROOT / "evidence/npu_source_v2" / s["path"]).read_bytes()).hexdigest() == s["sha256"]


def test_repository_links_and_import_compare_http_contract(tmp_path):
    import threading
    import urllib.request
    from urllib.error import HTTPError
    from kernelswarm.core import TaskStore
    from kernelswarm.server import make_server
    store = TaskStore(tmp_path / "tasks")
    server = make_server(store, 0, tmp_path / "evidence")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    def post(data):
        return urllib.request.urlopen(urllib.request.Request(base + "/api/npu-evidence/import", data=json.dumps(data).encode(), headers={"Content-Type":"application/json", "X-KernelSwarm":"1"}))
    try:
        d = json.load(urllib.request.urlopen(base + "/api/repositories/search?q=ReLU&platform=GitCode"))
        assert d["results"] and all(r["platform"] == "GitCode" for r in d["results"])
        r = recorded()
        name = json.load(post(r))["file"]
        assert json.load(urllib.request.urlopen(base + "/api/npu-evidence"))[0]["audit"]["valid"]
        r["speedup"] = 1000
        with pytest.raises(HTTPError) as e: post(r)
        assert e.value.code == 400
        comp = json.load(urllib.request.urlopen(base + f"/api/npu-comparison?left={name}&right={name}"))
        assert not comp["comparable"]
    finally:
        server.shutdown(); server.server_close()
