"""Exercise actual publication inputs through the additional CLI commands."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from plots_gen.dataio import DATA, StudyData, read_csv
from plots_gen.figures import generate
from plots_gen.metrics import polyline, scalar_projection
from plots_gen.phytmo import arc_resample, bootstrap_mean, parse_original

PROJECT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


def test_figures_567_from_unrelated_working_directory(tmp_path):
    output = tmp_path/'figures with spaces'
    result = subprocess.run([
        sys.executable,str(PROJECT/'run.py'),'figures','--figures','5','6','7',
        '--formats','svg','pdf','png','--output',str(output),
    ],cwd=tmp_path,capture_output=True,text=True,timeout=120)
    assert result.returncode==0,result.stderr
    for stem in ['Figure_5_methods','Figure_6_direction','Figure_7_sensitivity']:
        for suffix in ['svg','pdf','png']:
            assert (output/(stem+'.'+suffix)).is_file()
        tree = ET.parse(output/(stem+'.svg'))
        # In particular Figure 6's heatmap and colour bar must be SVG cells,
        # not low-resolution raster images hidden inside an SVG wrapper.
        assert not list(tree.iter(SVG+'image'))
        assert list(tree.iter(SVG+'text'))
    assert (output/'Figure_5_methods.pdf').read_bytes().startswith(b'%PDF')
    assert len(read_csv(output/'Figure_5_methods_A_data.csv'))==648
    assert len(read_csv(output/'Figure_5_methods_additive_data.csv'))==657
    direction = read_csv(output/'Figure_6_direction_data.csv')
    assert Counter(r['direction'] for r in direction)=={
        'q_to_r':81,'r_to_q':81,'bidirectional':81,
    }
    sensitivity = read_csv(output/'Figure_7_sensitivity_data.csv')
    assert len(sensitivity)==13
    centroid = next(r for r in sensitivity if r['variant']=='centroid_translation')
    assert [centroid[k] for k in ['increased','decreased','unchanged']]==['12','41','28']
    manifest = json.loads((output/'generation_manifest.json').read_text())
    assert manifest['figures']==['5','6','7']
    for filename,digest in manifest['output_sha256'].items():
        assert hashlib.sha256((output/filename).read_bytes()).hexdigest()==digest
    assert all('/publication/' not in p for p in manifest['input_sha256'])


def test_all_figures_and_original_historical_image(tmp_path):
    generate(['1','2','3','4','8','S1'],tmp_path,('svg','png'),dpi=100)
    assert (tmp_path/'Figure_2_historical_fit.png').read_bytes()==(DATA/'Stage2_Figure2_original.png').read_bytes()
    for stem in ['Figure_3_recorded_exercises','Figure_4_reference',
                 'Figure_8_external','Figure_S1_recorded_direction_examples']:
        assert not list(ET.parse(tmp_path/(stem+'.svg')).iter(SVG+'image'))
    assert len(read_csv(tmp_path/'recorded_exercise_selection.csv'))==12
    assert len(read_csv(tmp_path/'trajectory_figure_scores.csv'))==4
    people = read_csv(tmp_path/'Figure_8_external_participant_data.csv')
    assert len(people)==288
    assert len({r['participant'] for r in people})==25
    assert not {'A01','B01','C01','D01','E01'} & {r['participant'] for r in people}


def test_original_recorded_pair_matches_independent_segment_projection():
    data = StudyData()
    recorded = data.read_table('trajectory_figure_scores.csv')[0]
    q = data.coordinates(recorded['query_source'])[0][:,:3]
    r = data.coordinates(recorded['reference_source'])[0][:,:3]
    assert np.allclose(polyline(q,r),scalar_projection(q,r),rtol=1e-12,atol=1e-13)
    assert np.isclose(polyline(q,r).mean()*1000,float(recorded['directed_model_mm']))


def test_phytmo_participant_bootstrap_replays_actual_25_person_result():
    data = StudyData()
    people = [r for r in data.read_table('phytmo_participant_paired_changes.csv')
              if (r['exercise'],r['site'],r['variant'],r['method'],r['n_arc_points'])
              ==('EFE','left_forearm','original','polyline','201')]
    people.sort(key=lambda r:r['participant'])
    values = [float(r['delta_A']) for r in people]
    assert len(values)==25 and Counter(values)=={0.:23,-.25:1,-.5:1}
    lo,hi,seed = bootstrap_mean(values,'EFE|left_forearm|original|polyline')
    summary = next(r for r in data.read_table('phytmo_participant_summary.csv')
                   if (r['exercise'],r['site'],r['variant'],r['method'],r['n_arc_points'])
                   ==('EFE','left_forearm','original','polyline','201'))
    assert np.isclose(lo,float(summary['ci_low_mean_delta_A']))
    assert np.isclose(hi,float(summary['ci_high_mean_delta_A']))
    assert seed==int(summary['bootstrap_seed'])


def test_original_phytmo_member_is_consumed_without_extracting(tmp_path):
    dataset = PROJECT.parent/'PHYTMO'
    archive = dataset/'optical_selected.zip'
    if not archive.exists():
        pytest.skip('The raw PHYTMO subset lives alongside the project in pack/PHYTMO')
    rows = read_csv(dataset/'download_manifest.csv')
    record = next(r for r in rows if Path(r['member']).name=='A02EFE0_1_interp.csv')
    with ZipFile(archive) as z:
        assert len(z.namelist())==356
        raw = z.read(record['member'])
    assert hashlib.sha256(raw).hexdigest()==record['sha256']
    board = parse_original(raw)['shin2']
    assert board[3]=='included'
    path = arc_resample(board[0],201)
    assert path.shape==(201,3) and np.isfinite(path).all()
    assert np.array_equal(path[0],board[0][0])
    assert np.array_equal(path[-1],board[0][-1])
    assert not list(tmp_path.iterdir())


def test_invalid_figure_and_protected_output_fail(tmp_path):
    result = subprocess.run([sys.executable,str(PROJECT/'run.py'),'figures','--figures','99'],
                            cwd=tmp_path,capture_output=True,text=True,timeout=60)
    assert result.returncode==2 and 'invalid choice' in result.stderr
    with pytest.raises(ValueError,match='outside the packaged source data'):
        generate(['5'],DATA)
