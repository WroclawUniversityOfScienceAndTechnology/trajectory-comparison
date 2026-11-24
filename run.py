#!/usr/bin/env python3
"""Run the Medband comparison CLI using the active Python environment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from compare_mod import main


if __name__ == "__main__":
    sys.exit(main())
