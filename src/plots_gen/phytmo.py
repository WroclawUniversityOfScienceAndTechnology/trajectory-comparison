"""Reanalyse the bundled original PHYTMO optical CSVs under the saved protocol.

Whole-series geometry, no repetition segmentation. Optical board positions are
in physical metres and are not MedBand skeletal endpoints. Five development
participants are kept separate from the 25-person assessment partition.
"""
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import io
import json
import re
import sys
import numpy as np
from .dataio import read_csv, write_csv, write_json, sha256, StudyData
from .metrics import geometric, superiority

DEV = {'A01','B01','C01','D01','E01'}
N_BOOTSTRAP = 50000
TOL = 1e-12


def expected_members(dataset):
    rows = read_csv(Path(dataset) / 'download_manifest.csv')
    if len(rows) != 356 or len({r['member'] for r in rows}) != 356:
        raise ValueError('The fixed PHYTMO protocol requires 356 distinct original files')
    for row in rows:
        if not re.fullmatch(r'[ABCDE]\d\d(?:EFE|EAH|SQT)[01]_[12]_interp.csv',Path(row['member']).name):
            raise ValueError(f'Unexpected protocol member: {row["member"]}')
    return rows


def verify(dataset):
    dataset = Path(dataset)
    rows = expected_members(dataset)
    archive = dataset / 'optical_selected.zip'
    archive_record = json.loads((dataset / 'archive_manifest.json').read_text())
    if sha256(archive) != archive_record['sha256']:
        raise ValueError('PHYTMO archive checksum does not match archive_manifest.json')
    with ZipFile(archive) as z:
        if set(z.namelist()) != {r['member'] for r in rows}:
            raise ValueError('Archive members differ from the 356-file protocol')
        for i,row in enumerate(rows,1):
            raw = z.read(row['member'])
            if len(raw) != int(row['bytes']) or hashlib.sha256(raw).hexdigest() != row['sha256']:
                raise ValueError(f'PHYTMO member checksum mismatch: {row["member"]}')
            if i % 40 == 0:
                print(f'Verified {i}/{len(rows)} original PHYTMO files',flush=True)
    return dict(status='passed',files=len(rows),archive_sha256=archive_record['sha256'],
                uncompressed_bytes=sum(int(r['bytes']) for r in rows))


def parse_original(raw):
    """Exact original complete-case rule; missing positions exclude a whole site."""
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
    if not rows or 'Meters' not in rows[0]:
        raise ValueError('Unrecognised optical length unit; expected Meters')
    typ = next(i for i,r in enumerate(rows) if len(r)>1 and r[1]=='Type')
    names,types,quant,axes = rows[typ+1],rows[typ],rows[typ+3],rows[typ+4]
    samples = rows[typ+5:]
    out = {}
    for name in ('shin','thigh','shin2','thigh2'):
        indices = [next((i for i in range(len(names)) if names[i]==name and types[i]=='Rigid Body'
                        and quant[i]=='Position' and axes[i]==axis),None) for axis in 'XYZ']
        if None in indices:
            out[name] = (None,len(samples),1.,'missing rigid-body columns')
            continue
        p = np.array([[float(row[i]) if i<len(row) and row[i] else np.nan for i in indices]
                      for row in samples if row])
        if not len(p):
            out[name] = (None,0,1.,'empty series')
            continue
        missing = float((~np.isfinite(p).all(1)).mean())
        if missing>0:
            out[name] = (None,len(p),missing,'residual optical missingness')
            continue
        arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        if arc[-1]<=1e-12:
            out[name] = (None,len(p),0.,'degenerate path')
            continue
        out[name] = (p,len(p),0.,'included')
    return out


def arc_resample(p,n):
    arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    keep = np.r_[True,np.diff(arc)>1e-12]
    grid = np.linspace(0,arc[-1],n)
    return np.column_stack([np.interp(grid,arc[keep],p[keep,i]) for i in range(3)])


def bootstrap_mean(values,key):
    values = np.asarray(values,dtype=float)
    seed = int.from_bytes(hashlib.sha256(('participant-bootstrap-v1|'+key).encode()).digest()[:8],'little')
    rng = np.random.default_rng(seed)
    indices = rng.integers(0,len(values),size=(N_BOOTSTRAP,len(values)))
    lo,hi = np.quantile(values[indices].mean(axis=1),[.025,.975])
    return float(lo),float(hi),seed


def participant_tables(separation):
    pairs = defaultdict(dict)
    for row in separation:
        if row['partition']!='assessment' or row['direction'] not in ['q_to_r','bidirectional']:
            continue
        key = tuple(row[k] for k in ['participant','exercise','site','variant','method','n_arc_points'])
        pairs[key].setdefault(row['reference_series'],{})[row['direction']] = float(row['A'])
    people = []
    for key,rs in sorted(pairs.items()):
        if not all(set(r)=={'q_to_r','bidirectional'} for r in rs.values()):
            raise ValueError('Incomplete directed/bidirectional reference pairing')
        ids = sorted(rs)
        q = np.array([rs[i]['q_to_r'] for i in ids])
        b = np.array([rs[i]['bidirectional'] for i in ids])
        d = b-q
        delta = float(b.mean()-q.mean())
        people.append(dict(zip(['participant','exercise','site','variant','method','n_arc_points'],key),
                           n_references=len(ids),reference_ids=json.dumps(ids),A_directed=float(q.mean()),
                           A_bidirectional=float(b.mean()),delta_A=delta,reference_deltas=json.dumps(d.tolist()),
                           reference_increased=int(sum(d>TOL)),reference_decreased=int(sum(d< -TOL)),
                           reference_unchanged=int(sum(abs(d)<=TOL)),
                           net_zero_with_reference_changes=bool(abs(delta)<=TOL and np.any(abs(d)>TOL))))
    groups = defaultdict(list)
    for row in people:
        groups[tuple(row[k] for k in ['exercise','site','variant','method','n_arc_points'])].append(row)
    summaries = []
    for key,rows in sorted(groups.items()):
        rows.sort(key=lambda r:r['participant'])
        d = np.array([r['delta_A'] for r in rows])
        q = np.array([r['A_directed'] for r in rows])
        b = np.array([r['A_bidirectional'] for r in rows])
        q1,med,q3 = np.quantile(d,[.25,.5,.75])
        # Density excluded from the key, matching the saved protocol's common
        # participant-index draws across 101/201/401-point alternatives.
        lo,hi,seed = bootstrap_mean(d,'|'.join(key[:-1]))
        summaries.append(dict(zip(['exercise','site','variant','method','n_arc_points'],key),
            n_participants=len(rows),participant_ids=json.dumps([r['participant'] for r in rows]),
            n_reference_cells=sum(r['n_references'] for r in rows),mean_A_directed=float(q.mean()),
            mean_A_bidirectional=float(b.mean()),mean_delta_A=float(d.mean()),median_delta_A=float(med),
            q1_delta_A=float(q1),q3_delta_A=float(q3),min_delta_A=float(d.min()),max_delta_A=float(d.max()),
            participants_increased=int(sum(d>TOL)),participants_decreased=int(sum(d< -TOL)),
            participants_unchanged=int(sum(abs(d)<=TOL)),
            participants_net_zero_with_reference_changes=sum(r['net_zero_with_reference_changes'] for r in rows),
            participants_any_reference_increased=sum(r['reference_increased']>0 for r in rows),
            participants_any_reference_decreased=sum(r['reference_decreased']>0 for r in rows),
            directed_at_ceiling=int(sum(abs(q-1)<=TOL)),directed_at_least_095=int(sum(q>=.95-TOL)),
            mean_available_upward_headroom=float((1-q).mean()),ci_low_mean_delta_A=lo,ci_high_mean_delta_A=hi,
            bootstrap_replicates=N_BOOTSTRAP,bootstrap_seed=seed,
            interval_status='collapsed_observed_constant' if np.ptp(d)<=TOL else 'pointwise_percentile_95',
            resampling_unit='participant ID; common directed/bidirectional references averaged before resampling'))
    return people,summaries


def check_baseline(people,summaries):
    """Check every generated participant row and summary against retained results."""
    baseline = StudyData()
    counts = {}
    for filename,rows,fields in [
        ('phytmo_participant_paired_changes.csv',people,['participant','exercise','site','variant','method','n_arc_points']),
        ('phytmo_participant_summary.csv',summaries,['exercise','site','variant','method','n_arc_points']),
    ]:
        key = lambda r:tuple(str(r[k]) for k in fields)
        selected_points = {str(r['n_arc_points']) for r in rows}
        lookup = {key(r):r for r in baseline.read_table(filename) if r['n_arc_points'] in selected_points}
        if set(lookup) != {key(r) for r in rows}:
            raise ValueError(f'Recomputed row set differs from retained baseline: {filename}')
        for row in rows:
            old = lookup[key(row)]
            for column,value in row.items():
                if isinstance(value,int) and not isinstance(value,bool):
                    if value != int(old[column]):
                        raise ValueError(f'Baseline mismatch {filename}: {key(row)}, {column}')
                elif isinstance(value,float):
                    if not np.isclose(value,float(old[column]),rtol=1e-11,atol=1e-13):
                        raise ValueError(f'Baseline mismatch {filename}: {key(row)}, {column}')
                elif str(value) != old[column]:
                    raise ValueError(f'Baseline mismatch {filename}: {key(row)}, {column}')
        counts[filename] = len(rows)
    return dict(status='passed',matched_rows=counts)


def analyse(dataset,output,points=(201,),compare_baseline=True):
    dataset,output = Path(dataset).resolve(),Path(output).resolve()
    if output==dataset or dataset in output.parents:
        raise ValueError('PHYTMO results must be outside the original dataset directory')
    points = tuple(sorted(set(map(int,points))))
    members = expected_members(dataset)
    archive = dataset / 'optical_selected.zip'
    output.mkdir(parents=True,exist_ok=True)
    cache = {}
    inclusion = []
    groups = defaultdict(dict)
    # Parse development first without selecting a site, method or parameter.
    members.sort(key=lambda r:(Path(r['member']).name[:3] not in DEV,r['member']))
    with ZipFile(archive) as z:
        if set(z.namelist()) != {r['member'] for r in members}:
            raise ValueError('The archive does not contain the complete protocol selection')
        for index,row in enumerate(members,1):
            member = row['member']
            raw = z.read(member)
            if len(raw)!=int(row['bytes']) or hashlib.sha256(raw).hexdigest()!=row['sha256']:
                raise ValueError(f'PHYTMO member checksum mismatch: {member}')
            match = re.fullmatch(r'([ABCDE]\d\d)(EFE|EAH|SQT)([01])_([12])_interp.csv',Path(member).name)
            person,exercise,label,series = match.groups()
            for board,(p,n,missing,status) in parse_original(raw).items():
                mapping = ({'shin':'right_forearm','thigh':'right_upperarm','shin2':'left_forearm','thigh2':'left_upperarm'}
                           if exercise!='SQT' else {'shin':'right_shin','thigh':'right_thigh','shin2':'left_shin','thigh2':'left_thigh'})
                site = mapping[board]
                info = dict(participant=person,partition='development' if person in DEV else 'assessment',
                            exercise=exercise,label=label,series=series,site=site,board=board,n_original=n,
                            missing_fraction=missing,status=status,source=member,sha256=row['sha256'])
                inclusion.append(info)
                if p is not None:
                    groups[person,exercise,site][label,series] = info
                    for density in points:
                        cache[person,exercise,label,series,site,density] = arc_resample(p,density)
            if index%40==0:
                print(f'Parsed and hash-checked {index}/{len(members)} PHYTMO files',flush=True)
    write_csv(output/'phytmo_inclusion.csv',inclusion)
    scores = []
    for index,((person,exercise,site),recordings) in enumerate(sorted(groups.items()),1):
        for label,reference_series in sorted(recordings):
            if label!='0':
                continue
            reference = recordings[label,reference_series]
            for (query_label,query_series),query in sorted(recordings.items()):
                if (query_label,query_series)==(label,reference_series):
                    continue
                for density in points:
                    r = cache[person,exercise,label,reference_series,site,density]
                    for variant in ['original','initial_translation','centroid_translation']:
                        q = cache[person,exercise,query_label,query_series,site,density].copy()
                        if variant=='initial_translation':
                            q += r[0]-q[0]
                        if variant=='centroid_translation':
                            q += r.mean(0)-q.mean(0)
                        for method in ['points','polyline']:
                            for direction,value in geometric(q,r,method).items():
                                scores.append(dict(participant=person,partition=query['partition'],exercise=exercise,
                                    site=site,reference_series=reference_series,query_label=query_label,query_series=query_series,
                                    variant=variant,method=method,direction=direction,n_arc_points=str(density),score_m=value,
                                    query_source=query['source'],reference_source=reference['source']))
        if index%60==0:
            print(f'Scored {index}/{len(groups)} participant/exercise/site groups',flush=True)
    bypair = defaultdict(list)
    for row in scores:
        key = tuple(row[k] for k in ['participant','exercise','reference_series','query_label','query_series','variant','method','direction','n_arc_points'])
        bypair[key].append(row)
    combined = []
    for rows in bypair.values():
        if len(rows)==4:
            row = dict(rows[0],site='four_site_mean',score_m=float(np.mean([r['score_m'] for r in rows])),
                       query_source=' | '.join(r['query_source'] for r in rows))
            combined.append(row)
    scores += combined
    write_csv(output/'phytmo_scores.csv',scores)
    score_groups = defaultdict(list)
    fields = ['participant','partition','exercise','site','reference_series','variant','method','direction','n_arc_points']
    for row in scores:
        score_groups[tuple(row[k] for k in fields)].append(row)
    separation = []
    for key,rows in sorted(score_groups.items()):
        prescribed = [r['score_m'] for r in rows if r['query_label']=='0']
        departure = [r['score_m'] for r in rows if r['query_label']=='1']
        if prescribed and departure:
            separation.append(dict(zip(fields,key),n_prescribed=len(prescribed),n_departure=len(departure),
                                   A=superiority(departure,prescribed)))
    write_csv(output/'phytmo_separation.csv',separation)
    people,summaries = participant_tables(separation)
    write_csv(output/'phytmo_participant_paired_changes.csv',people)
    write_csv(output/'phytmo_participant_summary.csv',summaries)
    if compare_baseline:
        baseline = check_baseline(people,summaries)
    else:
        baseline = dict(status='not requested')
    info = dict(files=len(members),participants=len({r['participant'] for r in inclusion}),
        development_participants=sorted(DEV),assessment_participants=len({r['participant'] for r in inclusion if r['partition']=='assessment'}),
        included_site_series=sum(r['status']=='included' for r in inclusion),
        excluded_site_series=sum(r['status']!='included' for r in inclusion),
        excluded_reasons=dict(Counter(r['status'] for r in inclusion if r['status']!='included')),
        arc_points=list(points),score_rows=len(scores),separation_rows=len(separation),
        participant_rows=len(people),summary_rows=len(summaries),bootstrap_replicates=N_BOOTSTRAP,
        baseline_verification=baseline,python=sys.version,archive_sha256=sha256(archive),
        protocol_sha256=sha256(dataset/'PROTOCOL.md'),amendment_sha256=sha256(dataset/'REVIEW_AMENDMENT_PROTOCOL.md'),
        resampling_unit='participant ID; common references averaged within person',
        note='Whole-series optical board geometry; no MedBand hardware/anatomical/clinical validation. '
             'Post-review density and bootstrap analyses are exploratory; empirical constant intervals do not rule out unobserved effects.')
    write_json(output/'phytmo_analysis.json',info)
    return info
