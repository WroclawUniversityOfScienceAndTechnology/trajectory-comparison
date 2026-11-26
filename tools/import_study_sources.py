"""One-time, auditable import of the existing study evidence into pack.

Runtime figure generation does not use this script or external study directories.
Input directories are supplied explicitly by maintainers refreshing the evidence.
Existing package inputs are verified before replacement; no analysis is invented.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import shutil
from zipfile import ZipFile, ZIP_DEFLATED


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def normalise_historical_provenance(record):
    """Identify archived sources by filename/hash rather than manuscript paths."""
    image = record.get('original_png')
    if image:
        image['path'] = Path(image['path']).name
        image['path_scope'] = 'packaged plot data directory'
    for source in record.get('original_code', []):
        path = source.pop('path', None)
        if path:
            source['source_file'] = path.split('/Historical_Plotting/')[-1]
    return record


def normalise_amendment(text):
    # Preserve the protocol itself; omit only manuscript revision labels from
    # its introductory chronology. Dataset and algorithm release IDs are kept.
    import re
    return re.sub(r'(?<=original )v\d+(?:\.\d+)+\s+(?=results)', '', text)


def main():
    project = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True,
                        help='Study bundle with Reproducibility/outputs and Figures/Sources.')
    parser.add_argument('--phytmo-dir', type=Path, required=True,
                        help='PHYTMO cache with protocols, manifests and original PHYTMO members.')
    args = parser.parse_args()
    original = args.study_dir.resolve()
    external = args.phytmo_dir.resolve()
    data = project / 'src/plots_gen/data'
    dataset = project.parent / 'PHYTMO'
    data.mkdir(parents=True, exist_ok=True)
    dataset.mkdir(exist_ok=True)
    sources = []

    def copy(source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        label = ('study/' + source.relative_to(original).as_posix() if source.is_relative_to(original)
                 else 'phytmo/' + source.relative_to(external).as_posix())
        sources.append(dict(source=label,
                            packaged=str(target.relative_to(project.parent)),
                            sha256=digest(target), bytes=target.stat().st_size))

    outputs = original / 'Reproducibility/outputs'
    for name in ['figure_trial_scores.csv', 'reference_condition_separation.csv',
                 'perturbation_ranking_summary.csv', 'phytmo_participant_paired_changes.csv',
                 'phytmo_participant_summary.csv', 'input_manifest.csv',
                 'trajectory_figure_scores.csv', 'protocol_source_provenance.json',
                 'historical_figure_provenance.json']:
        copy(outputs / name, data / name)
    for name in ['MedBand_board_photograph.png', 'Stage2_Figure2_original.png']:
        copy(original / 'Figures/Sources' / name, data / name)
    with (outputs / 'coordinate_sources.csv').open(newline='') as stream:
        coordinates = list(csv.DictReader(stream))
    rows = []
    for row in coordinates:
        source = original / row['packaged']
        assert digest(source) == row['sha256']
        relative = Path(row['packaged']).relative_to('Figures/Sources/Coordinates')
        copy(source, data / 'recordings' / relative)
        rows.append(dict(source=row['source'], packaged='recordings/' + relative.as_posix(),
                         sha256=row['sha256'], bytes=row['bytes']))
    with (data / 'coordinate_sources.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name in ['PROTOCOL.md', 'REVIEW_AMENDMENT_PROTOCOL.md', 'download_manifest.csv',
                 'zenodo_record.json', 'zip_inventory.json']:
        copy(external / name, dataset / name)
    historical = data / 'historical_figure_provenance.json'
    historical.write_text(json.dumps(normalise_historical_provenance(json.loads(historical.read_text())), indent=2) + '\n')
    amendment = dataset / 'REVIEW_AMENDMENT_PROTOCOL.md'
    amendment.write_text(normalise_amendment(amendment.read_text()))
    # Keep the downloaded original CSV bytes, including columns not used by our
    # parser, in a standard ZIP rather than a newly synthesised trajectory format.
    with (dataset / 'download_manifest.csv').open(newline='') as stream:
        members = list(csv.DictReader(stream))
    archive = dataset / 'optical_selected.zip'
    if not archive.exists():
        pending = dataset / 'optical_selected.zip.partial'
        with ZipFile(pending, 'w', compression=ZIP_DEFLATED, compresslevel=1) as z:
            for i, row in enumerate(members, 1):
                source = external / 'PHYTMO' / row['member']
                assert digest(source) == row['sha256'], row['member']
                z.write(source, row['member'])
                if i % 40 == 0:
                    print(f'Packaged {i}/{len(members)} original PHYTMO files', flush=True)
        pending.replace(archive)
    with ZipFile(archive) as z:
        assert set(z.namelist()) == {r['member'] for r in members}
        for row in members:
            raw = z.read(row['member'])
            assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['member']
    (dataset / 'archive_manifest.json').write_text(json.dumps(dict(
        archive=archive.name, sha256=digest(archive), files=len(members),
        uncompressed_bytes=sum(int(r['bytes']) for r in members),
        note='Selected original EFE/EAH/SQT optical-interpolated rigid-body CSV members; repackaged without altering member bytes.',
    ), indent=2) + '\n')
    for row in sources:
        target = project.parent / row['packaged']
        current = digest(target)
        if current != row['sha256']:
            row['imported_sha256'] = row['sha256']
            row['sha256'] = current
            row['bytes'] = target.stat().st_size
    (data / 'source_manifest.json').write_text(json.dumps(dict(
        sources=sources, dataset='Retained MedBand and PHYTMO analysis inputs',
        source_roots={'study':'Directory supplied with --study-dir', 'phytmo':'Directory supplied with --phytmo-dir'},
        note='Recorded data and images are byte-preserved. Path/protocol metadata omit manuscript revision labels. No external study directory is required at runtime.',
    ), indent=2) + '\n')
    print(f'Imported {len(coordinates)} MedBand arrays and {len(members)} PHYTMO files into pack.')


if __name__ == '__main__':
    main()
