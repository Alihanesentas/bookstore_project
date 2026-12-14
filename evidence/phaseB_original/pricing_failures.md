# Phase B – Pricing tests on the ORIGINAL implementation

Recorded by Alihan (member A) on 14 Dec 2026, **before any fix**.

## Setup

| Item | Value |
|---|---|
| Code under test | `bookstore/` unchanged from baseline commit `208ca76` (checked with `git diff --quiet 208ca76 -- bookstore`) |
| Tests | `tests/test_pricing.py` as committed in `28ea23d` (58 tests) + `tests/test_starter.py` (2 tests) |
| Environment | Python 3.12.13 (uv-managed), pytest 8.4.2, pytest-cov 7.1.0, macOS – see `evidence/baseline/environment.txt` |

Commands (run from the project root):

```
python -m pytest tests/test_pricing.py -v -rf   > evidence/phaseB_original/pricing_pytest_v.txt
python -m pytest -v -rf                         > evidence/phaseB_original/all_tests_pytest_v.txt
```

## Results

| Run | Collected | Passed | Failed | File |
|---|---|---|---|---|
| Pricing tests only | 58 | 53 | 5 | `pricing_pytest_v.txt` |
| Full suite (starter + pricing) | 60 | 55 | 5 | `all_tests_pytest_v.txt` |

The full-suite run contains no orders tests yet (`tests/test_orders.py` is member B's work).
Both starter tests still pass.

## Failed tests

All values in "Actual" are copied from the assertion messages in `pricing_pytest_v.txt`.

| # | Test id | Req. | Call | Expected (spec) | Actual |
|---|---|---|---|---|---|
| 1 | `test_discount_rate_boundaries[BV-D5_R-P2]` | R-P2 | `discount_rate(10000, True, False)` | 15 | 10 |
| 2 | `test_discount_rate_boundaries[BV-D8_R-P3]` | R-P3 | `discount_rate(10000, True, True)` | 15 | 10 |
| 3 | `test_order_total_boundaries[BV-T5_R-P2_R-P6]` | R-P2, R-P6 | `order_total(10000, True, False, False)` | 9,000 | 9,500 |
| 4 | `test_discount_decision_table[DC1/DR1_R-P2_R-P3]` | R-P2, R-P3 | `discount_rate(10000, True, True)` | 15 | 10 |
| 5 | `test_discount_decision_table[DC2/DR1_R-P2]` | R-P2 | `discount_rate(10000, True, False)` | 15 | 10 |

## Observations (input for the 15 Dec defect report)

- All five failures share one input: **premium = True and subtotal = 10,000**. Every other
  premium case passes, including the neighbours 9,999 (BV-D4 → 10) and 10,001
  (BV-D6 → 15, BV-T6 → 9,001). The failure is therefore isolated to the exact threshold value.
- R-P2 says "at least 10,000 cents", so 10,000 must give 15%. The original code returns 10%,
  which points to `subtotal > 10000` in `discount_rate` (`bookstore/pricing.py`, line 4) where
  the requirement needs `>= 10000`. This is the single defect hypothesised in Phase A.
- Failure 3 is the same defect seen through `order_total`: with 10% instead of 15% the discount
  is 1,000 instead of 1,500, so the total is 9,500 instead of 9,000 (shipping 500 is correct).
- The coupon flag does not change the result at the threshold (failures 2 and 4 behave like
  1 and 5), so the "no stacking" part of R-P3 is not violated; the tests fail only because of
  the threshold.
- No failures in `shipping_fee` (R-P4, R-P5), the negative-subtotal checks (R-P1), rounding
  (R-P6) or shipping on the original subtotal (R-P7).
- The starter suite does not detect this defect: its only pricing test is
  `shipping_fee(5000, False, False)`.

The defect report (requirement, reproducing test, expected/actual, proposed correction) and the
fix commit are planned for 15 Dec. No code was changed in this step.
