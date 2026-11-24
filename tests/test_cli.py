"""Exercise the installed command and runner with real Medband recordings."""

import math
from pathlib import Path
import shutil
import subprocess
import sys

import matplotlib.pyplot as plt
import pytest

from compare_mod import main
from rgb_compare.rgb_plot import RgbPlot


ROOT = Path(__file__).resolve().parents[1]
RECORDINGS = ROOT / 'tests' / 'it' / 'test_plots'
REFERENCE = RECORDINGS / 'movementRecording-1594855278.csv'
MEASURED = RECORDINGS / 'movementRecording-1594855305.csv'


def run_command(command, *args, cwd):
    return subprocess.run(
        [*command, *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=90
    )


def assert_report(report, expected):
    lines = [line for line in report.splitlines()[1:] if line.strip()]
    assert len(lines) == 3 * len(expected)
    assert 'Polynomial 3' in report
    assert 'Euclidean error' in report
    assert 'Time poly' in report
    for filename, sample_count in expected.items():
        rows = [line.split(';') for line in lines if filename in line]
        assert len(rows) == 3
        for row in rows:
            errors = [float(value) for value in row[1:5]]
            assert all(math.isfinite(value) and value >= 0 for value in errors)
            assert int(row[5]) == sample_count


def test_installed_command_compares_all_bundled_recordings(tmp_path):
    result = run_command(
        ['trajectory-comparison'], '-i', REFERENCE, '-d', RECORDINGS, cwd=tmp_path
    )

    assert result.returncode == 0, result.stderr
    report = (tmp_path / 'out' / 'compare_1.csv').read_text()
    assert REFERENCE.name not in report
    assert_report(report, {
        'movementRecording-1594855285.csv': 50,
        MEASURED.name: 36,
        'movementRecording-1594855312.csv': 52,
        'movementRecording-1594855319.csv': 62,
        'movementRecording-1594888902.csv': 63,
    })


def test_runner_handles_spaces_repeated_inputs_and_matching_basenames(tmp_path):
    recording_dir = tmp_path / 'recordings with spaces'
    recording_dir.mkdir()
    reference = recording_dir / 'reference.csv'
    measured = recording_dir / 'measured recording.csv'
    same_basename = tmp_path / 'reference.csv'
    shutil.copyfile(REFERENCE, reference)
    shutil.copyfile(MEASURED, measured)
    shutil.copyfile(MEASURED, same_basename)
    output = tmp_path / 'reports with spaces' / 'comparison.csv'

    result = run_command(
        [sys.executable, str(ROOT / 'run.py')], '-i', reference,
        '-m', measured, '-m', measured, '-m', same_basename, '-g', '3', '-o', output,
        cwd=tmp_path,
    )

    assert result.returncode == 0, result.stderr
    assert_report(output.read_text(), {measured.name: 36, same_basename.name: 36})


def test_run_all_creates_trajectory_and_error_plots(tmp_path, monkeypatch):
    shown_figures = []
    monkeypatch.setattr(
        RgbPlot, 'showPlot', lambda: shown_figures.extend(plt.figure(num) for num in plt.get_fignums())
    )
    try:
        assert main([
            '-a', '-i', str(REFERENCE), '-m', str(MEASURED), '-g', '3',
            '-o', str(tmp_path / 'plots.csv'),
        ]) == 0
        assert len(shown_figures) == 6
        assert sum(figure.axes[0].name == '3d' for figure in shown_figures) == 2
    finally:
        plt.close('all')


@pytest.mark.parametrize('command', [
    ['trajectory-comparison'],
    [sys.executable, str(ROOT / 'run.py')],
    [sys.executable, str(ROOT / 'src' / 'compare_mod.py')],
])
def test_entry_points_propagate_failures(command, tmp_path):
    result = run_command(command, '-i', 'missing.csv', '-m', MEASURED, cwd=tmp_path)

    assert result.returncode == 2
    assert 'Reference recording does not exist' in result.stderr
    assert not (tmp_path / 'out').exists()


@pytest.mark.parametrize(('arguments', 'message'), [
    (['-m', str(REFERENCE)], 'No measured recordings'),
    (['-d', str(RECORDINGS / 'missing')], 'directory does not exist'),
    (['-m', str(MEASURED), '-m', 'missing.csv'], 'Measured recording does not exist'),
    (['-m', str(MEASURED), '-o', str(REFERENCE)], 'must not overwrite an input'),
])
def test_invalid_inputs_are_rejected(arguments, message, capsys):
    with pytest.raises(SystemExit) as result:
        main(['-i', str(REFERENCE), *arguments])

    assert result.value.code == 2
    assert message in capsys.readouterr().err
