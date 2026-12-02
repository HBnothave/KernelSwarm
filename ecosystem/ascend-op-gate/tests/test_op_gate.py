import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import op_gate


def write(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return path


def spec(tmp_path: Path, operator: str = "add") -> Path:
    return write(tmp_path, "spec.json", json.dumps({
        "operator": operator, "shape": [257], "dtype": "float32",
        "atol": 1e-5, "rtol": 1e-5, "seed": 7,
    }))


def test_correct_candidate_passes(tmp_path, capsys):
    candidate = write(tmp_path, "ok.py", "import numpy as np\ndef run(inputs):\n    return inputs['x'] + inputs['y']\n")
    code = op_gate.main(["--spec", str(spec(tmp_path)), "--candidate", str(candidate),
                         "--out", str(tmp_path / "report.json")])
    assert code == 0
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["pass"] is True
    assert report["cases"] and all(case["pass"] for case in report["cases"])


def test_tail_error_fails(tmp_path):
    candidate = write(tmp_path, "bad.py", "import numpy as np\ndef run(inputs):\n    out = (inputs['x'] + inputs['y']).copy()\n    out[-1] += 0.25\n    return out\n")
    code = op_gate.main(["--spec", str(spec(tmp_path)), "--candidate", str(candidate),
                         "--out", str(tmp_path / "report.json")])
    assert code == 1
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["pass"] is False
    assert report["failed_cases"]
    assert report["failed_cases"][0]["first_failure_index"] is not None


def test_gelu_uses_tanh_approximation(tmp_path):
    candidate = write(tmp_path, "gelu.py", (
        "import numpy as np\n"
        "def run(inputs):\n"
        "    x = inputs['x'].astype(np.float64)\n"
        "    return (0.5*x*(1+np.tanh(np.sqrt(2/np.pi)*(x+0.044715*x**3)))).astype(np.float32)\n"
    ))
    code = op_gate.main(["--spec", str(spec(tmp_path, "gelu")), "--candidate", str(candidate)])
    assert code == 0


def test_rejects_unsupported_operator(tmp_path):
    code = op_gate.main(["--spec", str(spec(tmp_path, "matmul")), "--candidate", str(tmp_path / "x.py")])
    assert code == 2
