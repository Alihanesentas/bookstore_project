# Online Bookstore testing project
Read the separate student project brief for the authoritative requirements and weekly tasks. Run commands from this directory using Python 3.12.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

The supplied tests are only a starting point. Preserve the original implementation in Git before making changes. Do not treat the implementation as the specification.

## Running the final tests

Use Python 3.12 and run all commands from this directory.

macOS / Linux:

    python3.12 -m venv .venv
    source .venv/bin/activate

Windows (PowerShell):

    py -3.12 -m venv .venv
    .venv\Scripts\Activate.ps1

Then, on every system:

    python -m pip install -r requirements.txt
    python -m pytest -v

Expected result: 107 passed (58 pricing, 47 orders, 2 starter tests).

Statement and branch coverage (one line; also writes `coverage.xml`):

    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Expected result: 50/50 statements and 26/26 branch outcomes.

If `python3.12 -m venv` fails on macOS, see `evidence/baseline/setup_troubleshooting.md`.

## Repeating the experiments

The mutation scripts export the last commit with `git archive`, so they need the Git repository and do not
work in the submitted ZIP. They never change the working tree.

    python evidence/mutation/run_mutants.py evidence/mutation/all_mutants.json evidence/mutation/runs_all
    python evidence/mutation/sweep_mutants.py

Flaky-test demonstration (not part of the test suite; some runs before the repair fail on purpose):

    python demos/flaky/run_demo.py

These commands overwrite the recorded results in `evidence/`.

## Project structure

| Folder | Content |
|---|---|
| `bookstore/` | Application (corrected; the original code is commit `208ca76`) |
| `tests/` | Final test suite |
| `docs/` | Test designs, traceability table, defect reports; in the repository also the report text |
| `evidence/` | Recorded outputs: baseline, original code, fixes, coverage, mutation, CI, flaky test |
| `demos/flaky/` | Demonstration of an order-dependent test and its repair |
