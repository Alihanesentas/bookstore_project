# Phase B – Orders tests after each fix

Recorded by Beşir (member B) on 15 Dec 2026. Defect reports: `docs/defects/orders_defects.md`.
Environment: as in `evidence/phaseB_original/environment_besir.txt` (Python 3.12.10,
pytest 8.4.2, Windows 11). Tests are unchanged since they were committed in `627b1e3`.

Each fix was applied alone and the orders tests were run before the next fix:

```
python -m pytest tests/test_orders.py -v -rf > evidence/phaseB_fixes/after_D-O1_orders_pytest_v.txt
python -m pytest tests/test_orders.py -v -rf > evidence/phaseB_fixes/after_D-O2_orders_pytest_v.txt
python -m pytest -v -rf                      > evidence/phaseB_fixes/all_tests_after_orders_fixes_pytest_v.txt
```

| Step | Code state | Orders tests | Failed tests | File |
|---|---|---|---|---|
| Before (14 Dec) | original `208ca76` | 41 passed, 4 failed | BV-Q5, BV-K2, BV-K5, ST-I5 | `../phaseB_original/orders_pytest_v.txt` |
| After D-O1 | + fix commit "Fix D-O1" | 44 passed, 1 failed | ST-I5 | `after_D-O1_orders_pytest_v.txt` |
| After D-O2 | + fix commit "Fix D-O2" | 45 passed, 0 failed | – | `after_D-O2_orders_pytest_v.txt` |

- D-O1 fixed exactly its three tests (BV-Q5, BV-K2, BV-K5) and broke none of the others.
- D-O2 fixed ST-I5 and broke none of the others; ST-I4, ST-I7 and ST-I8 still pass.

Full suite after both orders fixes (`all_tests_after_orders_fixes_pytest_v.txt`):
105 collected, 100 passed, 5 failed. The 5 failures are the pricing tests at the premium
threshold recorded in `../phaseB_original/pricing_failures.md` (BV-D5, BV-D8, BV-T5, DC1/DR1,
DC2/DR1). They belong to the pricing defect, which member A fixes in a separate commit. Both
starter tests pass.
