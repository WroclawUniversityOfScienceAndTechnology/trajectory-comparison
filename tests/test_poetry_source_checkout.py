"""Run Poetry before installing the project, matching its console fallback."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sysconfig
import venv

import pytest

PROJECT = Path(__file__).resolve().parents[1]


def test_poetry_uninstalled_source_checkout_supports_figures_and_comparisons(tmp_path):
    poetry = shutil.which('poetry')
    if poetry is None:
        pytest.skip('Poetry is needed to exercise its uninstalled-script fallback')
    checkout = tmp_path / 'source checkout'
    checkout.mkdir()
    for filename in ['pyproject.toml','poetry.toml','poetry.lock','readme.md','run.py']:
        shutil.copyfile(PROJECT / filename,checkout / filename)
    shutil.copytree(PROJECT / 'src',checkout / 'src',
                    ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    environment_dir = checkout / '.venv'
    venv.EnvBuilder(with_pip=False).create(environment_dir)
    bin_dir = environment_dir / ('Scripts' if os.name == 'nt' else 'bin')
    assert not (bin_dir / 'trajectory-comparison').exists()
    # Supply only the already installed dependencies. Python does not process
    # editable .pth files inside PYTHONPATH, so the source package remains
    # uninstalled and cannot accidentally load this test project's src path.
    environment = dict(os.environ, VIRTUAL_ENV=str(environment_dir),
                       PATH=str(bin_dir) + os.pathsep + os.environ['PATH'],
                       PYTHONPATH=sysconfig.get_path('purelib'),
                       POETRY_NO_INTERACTION='1')
    environment.pop('CONDA_PREFIX',None)
    environment.pop('POETRY_ACTIVE',None)
    figures = tmp_path / 'figures'
    generated = subprocess.run([
        poetry,'run','trajectory-comparison','figures','--figures','5','6','7',
        '--formats','svg','--output',str(figures),
    ],cwd=checkout,env=environment,capture_output=True,text=True,timeout=120)
    assert generated.returncode == 0,generated.stderr
    for stem in ['Figure_5_methods','Figure_6_direction','Figure_7_sensitivity']:
        assert (figures / (stem + '.svg')).is_file()
    manifest = json.loads((figures / 'generation_manifest.json').read_text())
    assert all(Path(path).is_relative_to(checkout) for path in manifest['input_sha256'])
    recordings = PROJECT / 'tests/it/test_plots'
    report = tmp_path / 'comparison.csv'
    compared = subprocess.run([
        poetry,'run','trajectory-comparison',
        '-i',str(recordings / 'movementRecording-1594855278.csv'),
        '-m',str(recordings / 'movementRecording-1594855305.csv'),'-o',str(report),
    ],cwd=checkout,env=environment,capture_output=True,text=True,timeout=120)
    assert compared.returncode == 0,compared.stderr
    assert 'Euclidean error' in report.read_text()
    assert not (bin_dir / 'trajectory-comparison').exists()
