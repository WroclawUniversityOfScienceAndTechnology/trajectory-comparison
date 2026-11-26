#!/usr/bin/env bash
# Create the same local Poetry environment used by CI.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

# Poetry otherwise reuses an activated environment from another checkout, even
# when in-project environments are enabled. Limit setup to this project's .venv.
unset VIRTUAL_ENV CONDA_PREFIX POETRY_ACTIVE

poetry env use python3.12
poetry install --no-interaction
poetry run python -c 'import sys; from pathlib import Path; from importlib.metadata import distribution; import trajectory_cli; expected = Path(sys.argv[1]) / "src/trajectory_cli.py"; actual = Path(trajectory_cli.__file__).resolve(); assert actual == expected.resolve(), f"CLI still points to {actual}, expected {expected}"; entry = next(e for e in distribution("trajectory-comparison").entry_points if e.name == "trajectory-comparison"); assert entry.value == "run:main", f"Stale console entry point: {entry.value}"' "$REPO_DIR"
printf 'Environment ready. Activate it with:\nsource "%s/.venv/bin/activate"\n' "$REPO_DIR"
