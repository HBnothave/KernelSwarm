import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kernelswarm.core import TaskStore

s = TaskStore(".build/sdk-check")
assert s.engine == "openjiuwen", s.engine_error


def wait(tid, states):
    for _ in range(300):
        t = s.read(tid)
        if t["status"] in states:
            return t
        time.sleep(.1)
    raise RuntimeError("Workflow timed out")


t = s.create("Add [8,1024] fp32")
t = wait(t["id"], {"awaiting_approval", "failed"})
assert t["status"] == "awaiting_approval", t
s.action(t["id"], "approve")
t = wait(t["id"], {"completed", "failed"})
assert t["status"] == "completed", t
print(json.dumps({"status": t["status"], "runtime": s.runtime, "receipts": t.get("workflow_receipts")}, indent=2))
output = Path("evidence/validation/openjiuwen_integration.json")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(t, ensure_ascii=False, indent=2), "utf-8")
