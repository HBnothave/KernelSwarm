"""Optional integration: runs the actual installed SDK, no mocked module."""
import asyncio

import pytest


def test_real_openjiuwen_executes_ordered_nodes_and_propagates_failure():
    pytest.importorskip("openjiuwen.core.workflow")
    from kernelswarm.oj_runtime import run_graph
    calls = []
    result = asyncio.run(run_graph(["spec", "prior", "design"], calls.append, "ks-test"))
    assert calls == ["spec", "prior", "design"]
    assert result["state"] == "COMPLETED"

    def fail(stage):
        calls.append(stage)
        if stage == "verify":
            raise ValueError("precision gate rejected")

    with pytest.raises(Exception):
        asyncio.run(run_graph(["implement", "verify", "optimize"], fail, "ks-fail"))
    assert "verify" in calls and "optimize" not in calls
