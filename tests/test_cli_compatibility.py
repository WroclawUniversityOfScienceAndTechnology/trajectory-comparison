"""Check the new dispatcher against the unchanged original comparison command."""
from pathlib import Path
import os
import subprocess
import sys

import pytest

PROJECT = Path(__file__).resolve().parents[1]
RECORDINGS = PROJECT / 'tests/it/test_plots'


@pytest.mark.parametrize('degree',[3,6])
def test_dispatcher_preserves_original_numerical_report_for_all_recordings(tmp_path,degree):
    reports = []
    for entry in [PROJECT/'src/compare_mod.py',PROJECT/'run.py']:
        output = tmp_path/(entry.stem+'.csv')
        result = subprocess.run([
            sys.executable,str(entry),'-i',str(RECORDINGS/'movementRecording-1594855278.csv'),
            '-d',str(RECORDINGS),'-g',str(degree),'-o',str(output),
        ],cwd=tmp_path,capture_output=True,text=True,timeout=90)
        assert result.returncode==0,result.stderr
        reports.append(output.read_bytes())
    # Includes all three method families, filtering and report formatting. This
    # compares real original samples, without substituting publication metrics.
    assert reports[0]==reports[1]


@pytest.mark.parametrize(('arguments','absent_module'),[
    (['figures','--list'],'compare_mod'),
    (['--help'],'plots_gen'),
])
def test_dispatcher_loads_only_the_selected_workflow(arguments,absent_module,tmp_path):
    script = '''import sys
sys.path.insert(0,sys.argv[1])
from trajectory_cli import main
try:
    result=main(sys.argv[3:])
except SystemExit as error:
    result=error.code
assert result==0
assert sys.argv[2] not in sys.modules, sys.argv[2]
'''
    result = subprocess.run([sys.executable,'-c',script,str(PROJECT/'src'),absent_module,*arguments],
                            cwd=tmp_path,env=dict(os.environ),capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stderr
