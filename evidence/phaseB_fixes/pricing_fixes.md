# Phase B – Pricing tests after the fix

Recorded by Alihan (member A) on 16 Dec 2026 (catch-up for the 15 Dec task).
Defect report: `docs/defects/pricing_defects.md`.
Environment: as in `evidence/baseline/environment.txt` (Python 3.12.13 uv-managed, pytest 8.4.2,
pytest-cov 7.1.0, macOS). `tests/test_pricing.py` is unchanged since it was committed in `28ea23d`
(checked with `git diff --quiet 28ea23d -- tests/test_pricing.py`).

The fix (commit "Fix D-P1") changes one operator in `bookstore/pricing.py` line 4:
`subtotal > 10000` → `subtotal >= 10000`. It was applied on top of member B's orders fixes
(D-O1, D-O2), so the full-suite run below is on the fully corrected code.

```
python -m pytest tests/test_pricing.py -v -rf > evidence/phaseB_fixes/after_D-P1_pricing_pytest_v.txt
python -m pytest -v -rf                       > evidence/phaseB_fixes/all_tests_after_all_fixes_pytest_v.txt
```

| Step | Code state | Pricing tests | Failed tests | File |
|---|---|---|---|---|
| Before (14 Dec) | original `208ca76` | 53 passed, 5 failed | BV-D5, BV-D8, BV-T5, DC1/DR1, DC2/DR1 | `../phaseB_original/pricing_pytest_v.txt` |
| After D-P1 | + fix commit "Fix D-P1" | 58 passed, 0 failed | – | `after_D-P1_pricing_pytest_v.txt` |

- D-P1 fixed exactly its five tests and broke none of the others; the neighbours BV-D4 (9,999 → 10)
  and BV-D6 (10,001 → 15) still pass.

Full suite after all three fixes (D-P1, D-O1, D-O2) (`all_tests_after_all_fixes_pytest_v.txt`):
105 collected, **105 passed, 0 failed** (2 starter + 58 pricing + 45 orders). This corrected,
passing state is the baseline for the coverage measurement and the mutation experiment.
