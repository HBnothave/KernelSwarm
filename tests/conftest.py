import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pytest  # noqa: E402

from ascendforge.config.settings import load_settings  # noqa: E402


@pytest.fixture()
def settings():
    return load_settings()


@pytest.fixture()
def repo_root() -> Path:
    return ROOT