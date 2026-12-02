"""V2 佐证材料单元测试（T18.1）。"""

from __future__ import annotations

from ascendforge.domain.evidence_packager import EvidencePackager, _sha256_file
from ascendforge.models.evidence import EvidenceKind


def test_collect_code_inventory():
    ep = EvidencePackager(out_dir="materials/_test_ev")
    inv = ep.collect_code_inventory(src_root="src/ascendforge")
    assert inv.total_files >= 5
    assert all(len(it.version_fingerprint) == 64 for it in inv.items if it.version_fingerprint)


def test_capture_excerpts_excerpt_fallback():
    ep = EvidencePackager(out_dir="materials/_test_ev")
    inv = ep.collect_code_inventory(src_root="src/ascendforge")
    arts = ep.capture_code_excerpts(inv, has_screenshot=False)
    assert len(arts) == 5
    assert all(a.kind == EvidenceKind.EXCERPT for a in arts)


def test_capture_run_evidence():
    ep = EvidencePackager(out_dir="materials/_test_ev")
    ev = ep.capture_run_evidence("a" * 64)
    assert len(ev) == 1
    assert ev[0].version_fingerprint == "a" * 64


def test_pack_evidence_manifest():
    ep = EvidencePackager(out_dir="materials/_test_ev")
    inv = ep.collect_code_inventory(src_root="src/ascendforge")
    arts = ep.capture_code_excerpts(inv, has_screenshot=False)
    run_ev = ep.capture_run_evidence(inv.items[0].version_fingerprint if inv.items else "a"*64)
    pkg = ep.pack_evidence(inv, arts, run_ev)
    assert pkg.manifest_sha256 and len(pkg.manifest_sha256) == 64
    assert pkg.inventory_path


def test_sha256_file():
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"test")
        fn = f.name
    h = _sha256_file(fn)
    import os; os.unlink(fn)
    assert len(h) == 64