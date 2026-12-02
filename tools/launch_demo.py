"""Cross-platform launcher. Installation is isolated to this checkout's .venv."""
import argparse
import importlib.util
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sdk", action="store_true", help="Install and enable the openJiuwen integration")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        print("Please use Python 3.11, 3.12 or 3.13.")
        return 1
    os.chdir(ROOT)
    env_dir = ROOT / ".venv"
    py = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        print("Creating isolated Python environment...", flush=True)
        venv.create(env_dir, with_pip=True)
    probe = subprocess.run([str(py), "-c", "import numpy"], capture_output=True)
    if probe.returncode:
        print("Installing NumPy for the local demo. First run needs network access...", flush=True)
        subprocess.run([str(py), "-m", "pip", "install", "-r", "requirements-demo.txt"], check=True)
    if args.sdk:
        print("Installing the complete openJiuwen SDK. This can take several minutes...", flush=True)
        subprocess.run([str(py), "-m", "pip", "install", "-r", "requirements-sdk.txt"], check=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    command = [str(py), "-m", "kernelswarm"]
    if not args.no_open:
        command.append("--open")
    return subprocess.call(command, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
