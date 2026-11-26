"""Prevent setup from installing into another checkout's active environment."""
from pathlib import Path
import json
import os
import subprocess


PROJECT = Path(__file__).resolve().parents[1]


def test_setup_ignores_another_active_python_or_conda_environment(tmp_path):
    commands = tmp_path / 'commands'
    commands.mkdir()
    log = tmp_path / 'poetry_calls.jsonl'
    poetry = commands / 'poetry'
    poetry.write_text(
        '#!/usr/bin/env python3\n'
        'import json, os, sys\n'
        'with open(os.environ["SETUP_TEST_LOG"], "a") as stream:\n'
        '    stream.write(json.dumps({"args": sys.argv[1:], "cwd": os.getcwd(), '
        '"activation": {k: os.environ.get(k) for k in '
        '["VIRTUAL_ENV", "CONDA_PREFIX", "POETRY_ACTIVE"]}}) + "\\n")\n'
    )
    poetry.chmod(0o755)
    environment = dict(os.environ, PATH=str(commands) + os.pathsep + os.environ['PATH'],
                       VIRTUAL_ENV=str(tmp_path / 'other-checkout/.venv'),
                       CONDA_PREFIX=str(tmp_path / 'other-conda'), POETRY_ACTIVE='1',
                       SETUP_TEST_LOG=str(log))
    result = subprocess.run(['bash',str(PROJECT / 'ci/fast_env_setup.sh')],
                            cwd=tmp_path, env=environment, text=True,
                            capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls
    assert all(call['cwd'] == str(PROJECT) for call in calls)
    assert all(all(value is None for value in call['activation'].values()) for call in calls)
    assert any(call['args'][:2] == ['env','use'] for call in calls)
    assert any(call['args'][:1] == ['install'] for call in calls)
