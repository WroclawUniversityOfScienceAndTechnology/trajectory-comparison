# Reproduce the MedBand article figures

These commands generate the numbered figures from the retained study results.
The code, plotting tables and 165 MedBand coordinate arrays are included in
`pack`. PHYTMO optical files are prepared locally with the
[`tools/README.md`](../tools/README.md) instructions; the large archive need not
be attached to the repository. You can move `pack` without the `publication`
directory. The manuscript and existing `pack/figures` files are not modified.

## 1. Install and generate Figures 5–7

Use Python 3.12 and Poetry 1.8 or newer. In a terminal, change into the project:

```bash
cd pack/trajectory-comparison
poetry env use python3.12
poetry install
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg
```

If your terminal already starts in `pack`, use `cd trajectory-comparison` instead.
All remaining commands in this guide run from that project directory. On Windows,
use `poetry env use 3.12` to select Python; the Python CLI arguments are the same.
Do not copy a virtual environment from another checkout; recreate it with Poetry
so installed command paths refer to this project.

The command produces:

```text
pack/figures/generated/Figure_5_methods.svg
pack/figures/generated/Figure_6_direction.svg
pack/figures/generated/Figure_7_sensitivity.svg
```

For vector PDF and a 400-dpi PNG as well:

```bash
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg pdf png
```

For another destination, including a path containing spaces:

```bash
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg --output "../figures/my revision"
```

`poetry run python run.py figures ...` is an equivalent source-code entry point.
No graphical windows, Word, Pandoc, compiler or network connection is needed.

### If `figures` reports that `-i/--ideal_pattern` is required

That message is from an older installed CLI. An activated environment from
another checkout can make Poetry run that copy, even while you are in this folder.
Run this project's source directly with its local interpreter:

```bash
cd /Users/aak/rep/pwr/medband/pack/trajectory-comparison
./.venv/bin/python run.py figures --figures 5 6 7 --formats svg
```

For a permanent terminal fix, leave the other active environment and reinstall
the current project:

```bash
deactivate
cd /Users/aak/rep/pwr/medband/pack/trajectory-comparison
./ci/fast_env_setup.sh
source .venv/bin/activate
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg
```

Use `deactivate` when a Python environment is active. The setup script clears
inherited activation variables in its own process and checks that the installed
module resolves to this checkout. It cannot change the parent terminal's active
environment, which is why `deactivate` and the final `source` command are separate.
To inspect the resolved module, run:

```bash
poetry run python -c 'import trajectory_cli; print(trajectory_cli.__file__)'
```

It should point to `pack/trajectory-comparison/src/trajectory_cli.py` in this checkout.

### If Poetry reports `No module named 'trajectory_cli'`

Activating an environment selects Python; it does not install the current project.
Refresh the installed console command from this checkout:

```bash
cd /Users/aak/rep/pwr/medband/pack/trajectory-comparison
poetry install --only-root
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg
```

If another checkout's environment is active, use the `deactivate` and setup steps
above first. The Poetry entry point now uses the existing `run.py` launcher,
which adds the checkout's `src` directory before importing `trajectory_cli`.
This also supports Poetry's fallback when the console script has not yet been
installed. A normal `poetry install` installs this launcher in the environment.
The direct source command remains available:

```bash
./.venv/bin/python run.py figures --figures 5 6 7 --formats svg
```

## 2. Generate every figure

```bash
poetry run trajectory-comparison figures --list
poetry run trajectory-comparison figures --all --formats svg pdf png
```

`--all` includes Figures 1–8 and supplementary Figure S1. By default these are
replotted from the retained, verified study outputs. To generate Figure 8 from a
fresh analysis of the original PHYTMO files, follow the next section.

| Article figure | Output stem | Inputs packaged with the Python project | What the command does |
| :-- | :-- | :-- | :-- |
| 1 | `Figure_1_system` | Authentic board photograph and documented placement/model schematic code | Recreates the system illustration; photograph remains an image |
| 2 | `Figure_2_historical_fit` | `Stage2_Figure2_original.png` | Reuses the exact original report image; creates SVG/PDF wrappers and copies the original PNG unchanged |
| 3 | `Figure_3_recorded_exercises` | Original coordinate CSVs plus `input_manifest.csv` | Plots four exercises with the same deterministic trial selection and original coordinates |
| 4 | `Figure_4_reference` | `figure_trial_scores.csv` | Replots the seven overhead-press reference medians for three registration settings |
| 5 | `Figure_5_methods` | `reference_condition_separation.csv`, `figure_trial_scores.csv` | Plots eight distributions of 81 reference-specific A values and 657 additive-residual outputs |
| 6 | `Figure_6_direction` | `reference_condition_separation.csv` | Plots all 21 scenario/site groups and 81 available reference cells for each of three directions |
| 7 | `Figure_7_sensitivity` | `perturbation_ranking_summary.csv` | Plots all 13 processing changes, each with increases/decreases/ties across 81 matched cells |
| 8 | `Figure_8_external` | Retained PHYTMO participant-pair/summary tables, or recomputed equivalents | Plots each participant's paired change and the mean with its pointwise interval |
| S1 | `Figure_S1_recorded_direction_examples` | Original coordinate CSVs and retained example scores | Replots actual favourable/adverse examples and checks their pair distances |

The plotting tables and coordinates are in `src/plots_gen/data` and are
also included in the wheel/source distribution. They are real archived measurements
or saved calculations from those measurements. The SHA-256 import record is
`source_manifest.json`; `coordinate_sources.csv` gives each original archive/member
name and original-byte checksum. All coordinate samples retain their headers.

SVGs for Figures 3–8 and S1 contain vector geometry and text. Figure 6 uses vector
heatmap cells and a vector colour bar, rather than an embedded raster heatmap.
Figure 1 embeds its authentic photograph, and Figure 2 remains a historical bitmap
inside SVG/PDF; changing the file container cannot recover missing vector detail.
No fitted coefficients or measurements are invented to turn Figure 2 into vectors.
`--dpi` affects PNG output; it does not change the quality of vector geometry.

The generated Figure 1 is the source-based system schematic, not a reconstruction
of any subsequent manual layout edits in Word. Review regenerated assets before
replacing figures in the article.

## 3. Recompute PHYTMO and use it for Figure 8

After following the [PHYTMO preparation guide](../tools/README.md), the selected
original files are in `pack/PHYTMO/optical_selected.zip`, accompanied by the
original member checksums, deposit metadata, attribution and the saved analysis
protocols. The local archive contains 356 original optical-interpolated
rigid-body CSVs for EFE, EAH and SQT, totalling 1,734,732,494 uncompressed bytes.
It is about 624 MiB compressed. It is a subset of the public deposit, not the
complete PHYTMO archive. The analysis reads the ZIP directly; extraction is unnecessary.

Verify both the local archive and all original members:

```bash
poetry run trajectory-comparison phytmo verify --dataset-dir ../PHYTMO
```

Recompute the primary 201-point analysis:

```bash
poetry run trajectory-comparison phytmo analyse --dataset-dir ../PHYTMO
poetry run trajectory-comparison figures --figures 8 --formats svg pdf png --phytmo-results ../results/phytmo
```

Or produce every article figure, with Figure 8 using these newly computed results:

```bash
poetry run trajectory-comparison figures --all --formats svg pdf png --phytmo-results ../results/phytmo
```

The analysis reads and hash-checks all 356 original CSV files, extracts measured
board XYZ positions in **physical metres**, and resamples each accepted whole
series at 201 equal accumulated-arc-length positions. It uses all three specified
coordinate settings (original, initial-point translation and centroid translation),
point-set and polyline comparisons, four comparison directions, and complete
matched four-site means. Every eligible prescribed series rotates as the reference
within the same participant, exercise and site. A reference is never its own query.

A01, B01, C01, D01 and E01 remain development participants. The other 25 people
form the assessment partition. Participant pairs first average the same eligible
references within each person. Pointwise percentile intervals use 50,000 resamples
of participant IDs with the original deterministic seeds. Reference rotations,
sites and individual coordinate samples are not treated as independent participants.

The fixed primary selection yields 1,388 included site/series arrays and 36
exclusions for missing rigid-body columns. It produces 61,968 scores, 20,640
reference-specific A values, 2,148 assessment participant-pair rows and 90 summary
rows. By default **every** generated participant row and summary is checked
against its retained counterpart, including confidence intervals. A mismatch
returns a nonzero exit status; the command does not silently replace the baseline.

For the exploratory density controls, resample the original CSVs directly at each
requested density:

```bash
poetry run trajectory-comparison phytmo analyse --dataset-dir ../PHYTMO --points 101 201 401 --output ../results/phytmo_all_densities
```

The plot in the manuscript still uses the 201-point, original-frame polyline
results. The 101/401-point alternatives and participant intervals belong to the
saved exploratory amendment, not a new untouched assessment. If you move the
dataset independently, provide `--dataset-dir /path/to/PHYTMO`. To explore deliberate
code changes, `--no-check-baseline` skips retained-result comparisons; original
CSV hashes remain checked. It should not be used to conceal an unexpected mismatch.

## 4. Outputs and evidence

The figure directory contains the requested SVG/PDF/PNG files and:

- `generation_manifest.json`: input/output SHA-256 hashes, figure selection,
  source-code hashes, versions and whether Figure 8 used retained or recomputed tables.
- `Figure_5_methods_A_data.csv` and `Figure_5_methods_additive_data.csv`: every
  value used by Figure 5.
- `Figure_6_direction_data.csv`: all 243 displayed values, with actual reference IDs.
- `Figure_7_sensitivity_data.csv`: the 13 displayed processing rows.
- `Figure_8_external_participant_data.csv` and `Figure_8_external_summary_data.csv`:
  the 288 individual participant/exercise/site values and relevant summaries.
- Coordinate-example selections, viewing parameters and checked pair scores when
  Figures 3 or S1 are requested.

The PHYTMO results directory contains:

| File | Contents |
| :-- | :-- |
| `phytmo_inclusion.csv` | Inclusion/exclusion for every original file/site, its input hash and participant partition |
| `phytmo_scores.csv` | Every computed pair/method/setting/direction/density score |
| `phytmo_separation.csv` | Reference-specific empirical pairwise superiority A |
| `phytmo_participant_paired_changes.csv` | Paired directed/bidirectional participant means and per-reference changes |
| `phytmo_participant_summary.csv` | Participant distributions, ceiling counts and bootstrap intervals |
| `phytmo_analysis.json` | Counts, protocol/archive hashes, runtime versions and baseline-verification outcome |

The primary 201-point results have been generated in `pack/results/phytmo` and
checked against the retained baseline. You can regenerate them with the commands
above. Plots from saved tables are quick; reanalysis also parses about 1.7 GB of
CSV text and performs tens of thousands of comparisons, so it takes longer.

## 5. Scope and attribution

The legacy `trajectory-comparison -i ... -m ...` command is preserved. Its historical
surface/nearest-point/Z-time calculations and filtered reports do **not** reproduce
the seven-family retrospective publication protocol. Use `figures` to reproduce
the article plots and `phytmo analyse` for the independent optical reanalysis.
The original `compare_mod.py` and `rgb_compare` sources are unchanged. The installed
command and `run.py` use the separate `trajectory_cli.py` dispatcher, which loads
the publication code only for the two new command branches.
Figures 5–7 replot the fixed MedBand study tables; they do not rerun the complete
290,206-score MedBand perturbation grid. Original synthetic stress tests (noise,
offset and expansion) remain labelled as computational tests, not measurements.

PHYTMO board positions and MedBand model endpoints are separate measurements
with different coordinate meanings. These comparisons do not establish MedBand
anatomical accuracy, clinical correctness or verified repetition completion.

PHYTMO is by Sara García-de-Villa, Ana Jiménez-Martín and Juan Jesús García-Domínguez,
V0.1 (2022), [dataset DOI 10.5281/zenodo.6319979](https://doi.org/10.5281/zenodo.6319979),
with [descriptor DOI 10.1038/s41597-022-01387-2](https://doi.org/10.1038/s41597-022-01387-2).
The supplied deposit metadata record CC BY 4.0. See [the retained attribution](../../PHYTMO/ATTRIBUTION.md)
for the licence, selection and repackaging statement. This licence does not apply
to the private MedBand recordings.

The maintainer-only `tools/import_study_sources.py` imports evidence from explicitly
supplied study and PHYTMO directories. It does not assume a manuscript revision
or a particular external directory name. Normal plotting and analysis do not call
it and do not read outside `pack`.
