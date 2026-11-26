"""Reproducible article plots and independent PHYTMO comparison.

These retained-study comparators differ from the legacy live-feedback CLI.
No new participant data or synthetic replacement recordings are generated.
"""
import os
import tempfile
from pathlib import Path

_project = Path(__file__).resolve().parents[2]
_cache = _project / '.cache/matplotlib' if (_project / 'pyproject.toml').is_file() else Path(tempfile.gettempdir()) / 'medband-matplotlib'
os.environ.setdefault('MPLCONFIGDIR', str(_cache))
