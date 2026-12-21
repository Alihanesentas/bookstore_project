# Phase C – Analysis of the supplied CI workflow

Prepared by Alihan (member A) on 21 Dec 2026.
File inspected: `.github/workflows/tests.yml`. It is unchanged since the baseline commit
`208ca76` (`git log -- .github` lists only that commit), so every CI run of this project used the
supplied workflow.

```yaml
name: Bookstore tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -r requirements.txt
      - run: python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: coverage
          path: coverage.xml
```

The values in the column "Observed" are taken from the log of run
[50504567591](https://github.com/Alihanesentas/bookstore_project/actions/runs/50504567591)
(push of `167c716`, 19 Dec 2026, green). The run made for today's evidence is recorded
separately in `successful_run.md`.

## 1. Element by element

| Element | Workflow line | What it does | Observed |
|---|---|---|---|
| Trigger | `on: [push, pull_request]` | Runs on every push to **any** branch and on every pull request. No branch or path filter, so a commit that only changes evidence or docs also runs the full suite. | 15 runs for the 25 commits since the baseline (`gh run list`, 21 Dec): each push starts **one** run on its newest commit, and we often pushed several commits together. |
| Runner | `runs-on: ubuntu-latest` | One job (`test`) on a fresh GitHub-hosted Linux VM. `latest` is a moving label: the image can change between runs without any change in the repository. | Image `ubuntu-26.04`, version `20261214.36.1`. |
| Checkout | `actions/checkout@v4` | Clones the pushed commit (shallow, depth 1) into the workspace. | `git log -1` = `167c716…`, the pushed commit. |
| Python version | `actions/setup-python@v5`, `python-version: '3.12'` | Installs the newest available **3.12.x** from the runner's tool cache. Only the minor version is fixed. | CPython **3.12.16** (`/opt/hostedtoolcache/Python/3.12.16/x64`). Our machines: 3.12.13 (A, macOS), 3.12.10 (B, Windows). |
| Installation | `python -m pip install -r requirements.txt` | Installs `pytest>=8,<9` and `pytest-cov>=5,<8`. Ranges, not pinned versions; no pip cache. | pytest 8.4.2, pytest-cov 7.1.0, coverage 7.18.0, pluggy 1.7.0 – the same versions as in A's local `.venv`. |
| Tests | `python -m pytest -v …` | Runs all of `tests/` verbosely. `python -m` puts the project root on `sys.path`, so `bookstore` is importable without installation. A failing test makes pytest exit with a non-zero status, which fails the step and the job (bash `-e`). | `107 passed in 0.33s`. |
| Coverage | `--cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | Measures statement **and** branch coverage of the `bookstore` package only (tests excluded). Prints the table with missing lines to the log and writes `coverage.xml`. No minimum is enforced (no `--cov-fail-under`), so low coverage never fails the job. | `TOTAL 50 0 26 0 100%`; `Coverage XML written to file coverage.xml`. |
| Artifact upload | `actions/upload-artifact@v4`, `if: always()` | Uploads `coverage.xml` as artifact `coverage`. `if: always()` makes this step run **even when the test step failed**, so a red run still has its coverage report. | Artifact `coverage`, 719 bytes, kept until 19 Mar 2027 (90-day default retention). |

## 2. What the workflow checks and what it does not

- **Regression check on every push.** Because the trigger has no filter and the job runs the whole
  suite, any change that breaks one of the 107 tests makes the run red. This is what the
  temporary-fault experiment of 22 Dec relies on.
- **Coverage is reported, not enforced.** A commit that deletes tests and lowers coverage would
  still produce a green run; the number must be read from the log or the artifact.
- **One environment only.** One OS (Linux) and one Python minor version (3.12). The suite also
  passes locally on macOS (A) and Windows (B), but CI itself does not test other platforms.
- **Floating versions.** `ubuntu-latest`, `3.12` and the version ranges in `requirements.txt`
  mean that two runs of the same commit can use different tool versions. For reproducibility we
  record the versions from each run's log (as in the table above) instead of assuming them.
- **Mutants are not run in CI.** The mutation experiment (`evidence/mutation/`) is run locally;
  mutants are never committed, so CI always tests the corrected code.

## 3. Differences between CI and our local runs

| | CI | Member A (local) | Member B (local) |
|---|---|---|---|
| OS | Ubuntu 26.04 | macOS (Darwin 25.2) | Windows 11 |
| Python | 3.12.16 (setup-python) | 3.12.13 (uv-managed; Homebrew 3.12 broken, see `../baseline/setup_troubleshooting.md`) | 3.12.10 |
| pytest / pytest-cov / coverage | 8.4.2 / 7.1.0 / 7.18.0 | 8.4.2 / 7.1.0 / 7.18.0 | 8.4.2 / 7.1.0 / 7.18.0 (`../phaseB_original/environment_besir.txt`) |
| Result | 107 passed on `167c716`, 100 % stmt / 100 % branch | 107 passed on `167c716` (21 Dec) | 107 passed on `a7c062d` (`../mutation/mutation_score.md` §1; `167c716` changed only evidence files) |

The same results on three operating systems and three Python patch versions, with identical
package versions, give no sign that the suite depends on the platform.
