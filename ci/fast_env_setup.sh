#!/usr/bin/env bash
# Create the same local Poetry environment used by CI.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

poetry env use python3.12
poetry install --no-interaction
printf 'Environment ready. Activate it with:\nsource "%s/.venv/bin/activate"\n' "$REPO_DIR"
