#!/usr/bin/env python3
"""Run the Medband comparison CLI using the active Python environment."""

import sys
from pathlib import Path

source_directory = Path(__file__).resolve().parent / "src"
if source_directory.is_dir():
    sys.path.insert(0, str(source_directory))

from trajectory_cli import main


if __name__ == "__main__":
    sys.exit(main())
