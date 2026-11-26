# Trajectory Comparison

`trajectory-comparison` compares movement trajectories recorded with the Medband system.
Choose a reference recording representing the desired movement, then compare one
or more measured recordings against it. The tool prints error statistics, saves
a report, and can display trajectories and error plots for visual inspection.

It provides three comparisons:

- **Spatial polynomial:** fit a polynomial surface `z = f(x, y)` to the reference
  and estimate each measured point's distance to that surface.
- **Euclidean:** find the nearest reference point for each measured 3D point.
- **Time polynomial:** fit `z = f(t)` to the reference and compare measured Z
  coordinates at their recorded time or sample index.

Errors are median-filtered before reporting. Coordinates are expected in meters.
The time comparison currently evaluates the Z coordinate only.

## Usage

Run these commands from `pack/trajectory-comparison` after `poetry install`.
The project's `pyproject.toml`, `poetry.lock` and `poetry.toml` contain the package,
dependency, command and local-environment configuration for both workflows.

### Original recording comparisons (`rgb_compare`)

Compare one recording against a reference:

```bash
poetry run trajectory-comparison -i tests/it/test_plots/movementRecording-1594855278.csv -m tests/it/test_plots/movementRecording-1594855305.csv -o out/comparison.csv
```

Compare a directory of recordings, or open the original interactive plots:

```bash
poetry run trajectory-comparison -i tests/it/test_plots/movementRecording-1594855278.csv -d tests/it/test_plots/ -o out/all-recordings.csv
poetry run trajectory-comparison -a -i tests/it/test_plots/movementRecording-1594855278.csv -m tests/it/test_plots/movementRecording-1594855305.csv
```

The original `src/rgb_compare` library, `compare_mod.RgbCmp`, comparison methods,
filtering, report format and comparison options are preserved. `compare_mod.py`
and every file in `rgb_compare` match the original project sources. A separate
`trajectory_cli.py` routes only the new `figures` and `phytmo` commands; ordinary
comparison arguments are passed to the original CLI.
Poetry uses `run.py` as its entry point. In a source checkout, this launcher adds
the local `src` directory to the import path before loading the dispatcher.

### Article figures and PHYTMO

The additional commands reproduce the figures from the packaged study evidence.
They use the retained analysis definitions,
which differ from the three legacy comparisons described above.

From **this directory** (`pack/trajectory-comparison`):

```bash
poetry install
poetry run trajectory-comparison figures --figures 5 6 7 --formats svg
poetry run trajectory-comparison figures --all --formats svg pdf png
```

Results go to `../figures/generated`, preserving the existing article figures.
The source runner works with the same options:
`poetry run python run.py figures --figures 5 6 7 --formats svg`.
If Poetry selects an older activated environment, use
`./.venv/bin/python run.py figures --figures 5 6 7 --formats svg` directly.
See [the environment troubleshooting steps](docs/ARTICLE_FIGURES.md#if-figures-reports-that--i--ideal_pattern-is-required).

PHYTMO is an optional external dataset and its large archive does not need to
be attached to this repository. Prepare the selected original inputs by
following the [PHYTMO download and setup guide](tools/README.md), then
recompute the comparisons and Figure 8:

```bash
poetry run trajectory-comparison phytmo verify --dataset-dir ../PHYTMO
poetry run trajectory-comparison phytmo analyse --dataset-dir ../PHYTMO --output ../results/phytmo
poetry run trajectory-comparison figures --figures 8 --formats svg pdf png --phytmo-results ../results/phytmo
```

The analysis hashes every original input, keeps development participants separate,
recomputes participant pairs and 50,000-resample intervals, and checks all generated
participant results against the retained study tables. No download or access to
`publication/` is required. See the complete [article figure guide](docs/ARTICLE_FIGURES.md)
for figure-to-input mappings, SVG limitations, densities, output files and attribution.

## Requirements and installation

Install **Python 3.12** and **Poetry 1.8 or newer**. Python 3.12 matches the
`package_generator` development workflow. See the
[Poetry installation guide](https://python-poetry.org/docs/#installation).

From the `trajectory-comparison` project root:

```bash
poetry env use python3.12
poetry install
```

The checked-in `poetry.toml` makes Poetry create a local `.venv` directory.
`poetry.lock` pins runtime and test dependencies. Commit both configuration files
and the lock file; `.venv` and generated output are ignored by Git.

You can run all commands with `poetry run`, without activating the environment.
To activate it manually on Linux/macOS:

```bash
source .venv/bin/activate
```

On Windows PowerShell, use `poetry env use 3.12` to select Python, run
`poetry install`, and activate with:

```powershell
.\.venv\Scripts\Activate.ps1
```

Run `deactivate` to leave the environment. In your IDE, select `.venv/bin/python`
(or `.venv\Scripts\python.exe` on Windows) as the project interpreter.

On Linux/macOS, `./ci/fast_env_setup.sh` performs the two setup commands above.

## Quick start with the included recordings

Compare two recordings and save statistics without opening plots:

```bash
poetry run trajectory-comparison \
  -i tests/it/test_plots/movementRecording-1594855278.csv \
  -m tests/it/test_plots/movementRecording-1594855305.csv \
  -o out/comparison.csv
```

Compare every recording in a directory, including its subdirectories:

```bash
poetry run trajectory-comparison \
  -i tests/it/test_plots/movementRecording-1594855278.csv \
  -d tests/it/test_plots/ \
  -o out/all-recordings.csv
```

This example compares five measured recordings: four in `test_plots/` and one in
`test_plots/zly/`. The reference file itself is excluded automatically. The files
are sample recordings; select your own reference when evaluating new movements.

To display trajectory, approximation, and error plots, add `-a`:

```bash
poetry run trajectory-comparison \
  -a \
  -i tests/it/test_plots/movementRecording-1594855278.csv \
  -m tests/it/test_plots/movementRecording-1594855305.csv
```

Plots open in Matplotlib windows; close them to finish the command. A graphical
Matplotlib backend is required for interactive windows. For use without a display,
omit `-a`, `-p`, and `-e`, and select the `Agg` backend if needed:

```bash
MPLBACKEND=Agg poetry run trajectory-comparison \
  -i tests/it/test_plots/movementRecording-1594855278.csv \
  -d tests/it/test_plots/
```

The existing runner accepts the same arguments:

```bash
poetry run python run.py -h
# After activating .venv:
python run.py -i tests/it/test_plots/movementRecording-1594855278.csv -d tests/it/test_plots/
```

## Command-line options

```bash
poetry run trajectory-comparison --help
```

| Option | Meaning |
| --- | --- |
| `-i`, `--ideal_pattern` | Required reference recording. |
| `-m`, `--measured_pattern` | Measured recording; repeat `-m` for multiple files. |
| `-d`, `--measured_pattern_dir` | Recursively discover `.csv` and `.med` files; use instead of `-m`. |
| `-g`, `--poly_deg` | Polynomial degree from 1 to 7; default: 6. |
| `-o`, `--output` | Report file; default: `out/compare_1.csv`, relative to the current directory. |
| `-p`, `--plot` | Show trajectory and approximation plots. |
| `-e`, `--plot_error` | Show error plots. |
| `-a`, `--run_all` | Show both trajectory and error plots. |
| `-h`, `--help`, `-q`, `--qhelp` | Show usage. |

The output directory is created automatically. Keep reports outside directories
used with `-d`, so subsequent runs discover only recordings. Invalid paths or
recording data cause a nonzero exit status and an explanatory error message.

## Recording format

Input files use comma-separated values with an `X,Y,Z` or `X,Y,Z,t` header.
Medband metadata before the header is optional:

```csv
Band:,Default
Placement:,Default
Coefficients:,
Quality:,
X,Y,Z
-0.209,1.580,0.012
-0.208,1.583,0.020
-0.207,1.585,0.028
```

With timestamps, use:

```csv
X,Y,Z,t
-0.209,1.580,0.012,0
-0.208,1.583,0.020,20
-0.207,1.585,0.028,40
```

Use a full recording for comparison; the short snippets above illustrate the
format. Timestamps are preserved as supplied, so use the same time units and
origin for reference and measured recordings. When `t` is absent, as in the
included reference files, the parser uses the zero-based sample index. In that
case, the time polynomial compares sample positions and does not measure actual
movement timing. Use recordings with consistent sampling when comparing them.
Time comparisons use the supplied timestamps or sample indices directly; longer
recordings can evaluate the time polynomial beyond the reference recording's range.

## Output report

The report is printed to the terminal and saved to the selected file. It retains
the original section-based, semicolon-separated format, with sections labelled
`Polynomial 3 ...`, `Euclidean error`, and `Time poly ...`. Although the default
extension is `.csv`, this is a sectioned report rather than one rectangular CSV
table. Each section contains the following statistics for each measured recording:

| Field | Meaning |
| --- | --- |
| `name` | Measured recording filename. |
| `eps_odw[m]` | Mean error in meters. |
| `eps_odww[m]` | Weighted mean error; errors above 0.15 m receive weight 10, others weight 1. |
| `max_err[m]` | Maximum filtered error. |
| `min_err[m]` | Minimum filtered error. |
| `cmp_no` | Number of compared samples. |

With the short bundled reference, the default degree of 6 produces a SciPy
`OptimizeWarning` because the spatial fit has more coefficients than reference
samples, so coefficient covariance cannot be estimated. Statistics are still
written. Use a lower degree, for example `-g 3`, to reduce the number of coefficients.

## Development and CI

Run the tests, including comparisons against the bundled recordings:

```bash
poetry run pytest
```

Validate the dependency lock and build installable packages:

```bash
poetry check --lock
poetry build
```

`ci/pipeline` runs these checks in Jenkins with Python 3.12 and Poetry installed
on the agent. It uses `.venv`, runs Matplotlib without a display, publishes JUnit
test results, and archives the wheel and source distribution. Local setup and CI
use the same `pyproject.toml` and `poetry.lock`.

Runtime dependencies are SciPy for fitting/filtering and Matplotlib for plots;
NumPy for array calculations is also declared directly. The same locked versions
are used by the original comparisons and the article plotting code. Pytest belongs
to the development group.
To install only the application dependencies, use `poetry install --only main`.

To update dependencies deliberately, edit `pyproject.toml` or use `poetry add`,
then run `poetry lock` and `poetry install`. Commit the updated lock file together
with the configuration change.
