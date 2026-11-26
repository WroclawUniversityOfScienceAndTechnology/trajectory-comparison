# Development environment

Install Python 3.12 and Poetry 1.8 or newer on the host, then run:

```bash
./ci/fast_env_setup.sh
source .venv/bin/activate
```

Poetry creates `.venv` in the repository and installs the dependencies pinned in
`poetry.lock`. Run commands with `poetry run` or activate this environment first.
If another environment is already active, run `deactivate` before setup and
activation. The setup script ignores inherited environment activation variables
and verifies that the installed CLI module comes from this checkout.

See the [project README](../readme.md) for setup on Windows, example comparisons,
input formats, output statistics, and test commands.

`ci/pipeline` is a Jenkins pipeline that uses the same Poetry environment on an
agent with Python 3.12 and Poetry already installed. It runs the tests, publishes
JUnit results, and archives the wheel and source distribution. Matplotlib uses
the `Agg` backend for tests without a graphical display.
