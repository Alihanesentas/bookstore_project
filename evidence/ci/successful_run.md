# Phase C – Successful CI run (run 1 of 3)

Recorded by Alihan (member A) on 21 Dec 2026. This is the first of the three runs the brief asks
for (successful run → run with a temporary fault → run after restoring the code); runs 2 and 3
follow on 22 Dec.

| Item | Value |
|---|---|
| Run | [50792213720](https://github.com/Alihanesentas/bookstore_project/actions/runs/50792213720) |
| Job | [test – 156745010745](https://github.com/Alihanesentas/bookstore_project/actions/runs/50792213720/job/156745010745) |
| Trigger | `push` to `main` of commits `873c74e`, `44bb56a`, `cb38ce1` (head `cb38ce1`) |
| Code under test | corrected implementation (fixes D-P1, D-O1, D-O2), 107 tests |
| Started | 2026-12-21 11:37:55 UTC |
| Conclusion | **success** |
| Runner image | `ubuntu-26.04`, version `20261214.36.1` |
| Python | CPython 3.12.16 (from `actions/setup-python@v5`, `python-version: '3.12'`) |
| Installed | coverage 7.18.0, iniconfig 2.3.1, packaging 26.4, pluggy 1.7.0, pygments 2.21.0, pytest 8.4.2, pytest-cov 7.1.0 |
| Tests | `107 passed in 0.33s` |
| Coverage | `TOTAL 50 0 26 0 100%` → statement 50/50 = 100 %, branch 26/26 = 100 % |
| Artifact | `coverage` (`coverage.xml`), 720 bytes, ID 17433113176, kept until 2027-03-21 |

## Files

- `run_success/run_50792213720.log` – full log of every step (`gh run view 50792213720 --log`).
  Lines 171–296: pytest output with all 107 `PASSED` lines and the coverage table;
  line 325: artifact upload. Secrets in the log are masked by GitHub (`token: ***`).
- `run_success/run_50792213720_summary.txt` – run summary (`gh run view 50792213720`).
- `run_success/screenshot_run_50792213720.png` – screenshot of the run page (to be added; it
  could not be taken from the command line on 21 Dec).

## How the log maps to the workflow

| Workflow step | Log evidence |
|---|---|
| `actions/checkout@v4` | `git checkout --progress --force -B main refs/remotes/origin/main`, `git log -1` = `cb38ce1…` |
| `actions/setup-python@v5` | `Successfully set up CPython (3.12.16)` |
| `pip install -r requirements.txt` | `Successfully installed … pytest-8.4.2 pytest-cov-7.1.0` |
| `pytest -v --cov … --cov-report=xml` | `platform linux -- Python 3.12.16, pytest-8.4.2`, 107 × `PASSED`, `Coverage XML written to file coverage.xml`, `107 passed` |
| `upload-artifact@v4` (`if: always()`) | `Artifact coverage has been successfully uploaded! Final size is 720 bytes.` |

The result is identical to the local run on the same code (107 passed on macOS, Python 3.12.13)
and to the previous green run 50504567591 on `167c716`; see `workflow_analysis.md` for the
analysis of each workflow element.
