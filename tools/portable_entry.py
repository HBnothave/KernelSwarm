"""Frozen local mode, entirely offline after unzip. SDK source path also provided."""
import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    root = Path(sys.executable).resolve().parent
    os.chdir(root)
    if "--open" not in sys.argv and "--no-open" not in sys.argv:
        sys.argv.append("--open")
    if "--no-open" in sys.argv:
        sys.argv.remove("--no-open")

from kernelswarm.server import main

main()
