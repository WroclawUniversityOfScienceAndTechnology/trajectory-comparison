# Prepare the PHYTMO data

This folder contains the small manifests and the script needed to prepare the
PHYTMO input data locally. The large dataset archive does not need to be
attached to or committed with the repository.

`prepare_phytmo.py` downloads only the **356 original optical-interpolated CSV
files** used for the EFE, EAH and SQT path comparisons. It reads those members
from the official [PHYTMO Zenodo record](https://zenodo.org/records/6319979)
using HTTP byte ranges, so it does not download the full 3.7 GB archive. The
selected members account for about 496 MB of compressed source data and 1.73 GB
of original CSV contents. The resulting local ZIP is about 624 MiB with the
current compressor.

The script uses only the Python standard library. It verifies each selected
file against the SHA-256 and ZIP CRC recorded in `tools/phytmo/download_manifest.csv`,
then writes the original CSV bytes into `pack/PHYTMO/optical_selected.zip`.
It also copies the small manifests, protocol and attribution files there. The
analysis reads this ZIP directly; you do not need to extract its contents.

## Download and prepare

Run these commands from the `pack/trajectory-comparison` directory:

```bash
# Show the source, selected size and destination without downloading anything.
python3 tools/prepare_phytmo.py --plan

# Download, verify and prepare the selected inputs in ../PHYTMO.
python3 tools/prepare_phytmo.py

# Verify the prepared ZIP and its member checksums later.
python3 tools/prepare_phytmo.py --verify-only
```

The download can take time. If it is interrupted, run the same preparation
command again; verified members in `../PHYTMO/optical_selected.zip.partial`
are kept and skipped. Do not delete or rename the partial ZIP if you want to
resume. Once all members pass their checks, it is renamed to
`optical_selected.zip`.

Install the project dependencies if needed, then recompute and verify the path
comparisons:

```bash
poetry install
poetry run trajectory-comparison phytmo verify --dataset-dir ../PHYTMO
poetry run trajectory-comparison phytmo analyse \
  --dataset-dir ../PHYTMO \
  --output ../results/phytmo
poetry run trajectory-comparison figures --figures 8 --formats svg pdf png \
  --phytmo-results ../results/phytmo
```

`analyse` uses the included protocol and checks its generated participant
results against the retained baseline by default. Its CSVs and verification
report are written to `pack/results/phytmo`; the input ZIP remains unchanged.
For the complete list of analysis outputs and methods, see
[`docs/ARTICLE_FIGURES.md`](../docs/ARTICLE_FIGURES.md).

## Choose another data location

By default, preparation creates `pack/PHYTMO`, alongside this project. To keep
the data elsewhere, provide an output directory:

```bash
python3 tools/prepare_phytmo.py --dataset-dir /data/medband/PHYTMO
poetry run trajectory-comparison phytmo verify --dataset-dir /data/medband/PHYTMO
poetry run trajectory-comparison phytmo analyse \
  --dataset-dir /data/medband/PHYTMO \
  --output /data/medband/results/phytmo
poetry run trajectory-comparison figures --figures 8 --formats svg pdf png \
  --phytmo-results /data/medband/results/phytmo
```

Keep `optical_selected.zip` together with the manifests copied by the
preparation script. Passing `--dataset-dir` tells the analysis commands where
to find them. The output directory can be placed separately.

## Use a manual download or extracted archive

If your network does not support the script's byte-range requests, download
`PHYTMO.zip` from the [Zenodo record](https://zenodo.org/records/6319979) in a
browser, then let the script select and check the needed files:

```bash
python3 tools/prepare_phytmo.py \
  --source-zip /path/to/PHYTMO.zip \
  --dataset-dir ../PHYTMO
```

Alternatively, if you already extracted the archive, pass the directory that
contains the `optical interp/` folder (keep the space in that name):

```bash
python3 tools/prepare_phytmo.py \
  --source-dir "/path/to/extracted/PHYTMO" \
  --dataset-dir ../PHYTMO
```

The manual options still create the same 356-file subset and perform the same
per-file checks. They do not copy or modify the full archive or extracted
source files.

## Files in this folder

- `prepare_phytmo.py` — download/import, resume, subset and checksum-verify the
  original PHYTMO inputs.
- `phytmo/download_manifest.csv` — selected source member paths, byte counts,
  checksums and ZIP CRCs.
- `phytmo/selected_zip_inventory.json` — source ZIP locations used for the
  smaller range download.
- `phytmo/source.json` — official Zenodo record, download endpoint and archive
  details.
- `phytmo/PROTOCOL.md`, `phytmo/REVIEW_AMENDMENT_PROTOCOL.md` and
  `phytmo/ATTRIBUTION.md` — analysis specification and dataset attribution.

The source is PHYTMO by Sara García-de-Villa, Ana Jiménez-Martín and Juan Jesús
García-Domínguez, licensed CC BY 4.0. Retain the attribution in
[`phytmo/ATTRIBUTION.md`](phytmo/ATTRIBUTION.md) when reusing the selected data.
