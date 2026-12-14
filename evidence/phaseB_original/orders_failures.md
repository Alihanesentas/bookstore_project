# Phase B – Orders tests on the ORIGINAL implementation

Recorded by Beşir (member B) on 14 Dec 2026, **before any fix**.

## Setup

| Item | Value |
|---|---|
| Code under test | `bookstore/` unchanged from baseline commit `208ca76` (checked with `git diff --quiet 208ca76 -- bookstore`) |
| Tests | `tests/test_orders.py` (45 tests) + `tests/test_pricing.py` (58 tests) + `tests/test_starter.py` (2 tests) |
| Environment | Python 3.12.10, pytest 8.4.2, pytest-cov 7.1.0, Windows 11 – see `environment_besir.txt` |

Commands (run from the project root):

```
python -m pytest tests/test_orders.py -v -rf   > evidence/phaseB_original/orders_pytest_v.txt
python -m pytest -v -rf                        > evidence/phaseB_original/all_tests_incl_orders_pytest_v.txt
```

## Results

| Run | Collected | Passed | Failed | File |
|---|---|---|---|---|
| Orders tests only | 45 | 41 | 4 | `orders_pytest_v.txt` |
| Full suite (starter + pricing + orders) | 105 | 96 | 9 | `all_tests_incl_orders_pytest_v.txt` |

The 9 failures of the full suite are the 5 pricing failures already recorded in
`pricing_failures.md` plus the 4 orders failures below. Both starter tests still pass.

## Failed tests

"Actual" is taken from the error messages in `orders_pytest_v.txt`. The status and stock values
after the failing call were read from the original code by repeating the test steps.

| # | Test id | Req. | Steps | Expected (spec) | Actual |
|---|---|---|---|---|---|
| 1 | `test_place_valid_boundaries[BV-Q5_R-O5_R-O7]` | R-O5, R-O7 | stock 5, `place('O1','A',5,2000)` | order PLACED, total 11,000, stock 0 | `ValueError: insufficient stock`, stock 5, no order |
| 2 | `test_place_valid_boundaries[BV-K2_R-O5_R-O7]` | R-O5, R-O7 | stock 1, `place('O1','A',1,2000)` | order PLACED, total 3,000, stock 0 | `ValueError: insufficient stock`, stock 1, no order |
| 3 | `test_second_order_within_remaining_stock[BV-K5_R-O5_R-O7]` | R-O5, R-O7 | stock 5, `place` 3, then `place('O2','A',2,2000)` | O2 PLACED, total 5,000, stock 0 | `ValueError: insufficient stock`, stock 2 |
| 4 | `test_shipped_is_terminal[ST-I5_R-O8_R-O11]` | R-O8, R-O11 | stock 5, `place` 2, `ship`, `cancel('O1')` | `ValueError`, status SHIPPED, stock 3 | no exception (`DID NOT RAISE`), status CANCELLED, stock 5 |

## Observations (input for the 15 Dec defect reports)

### Defect 1 – ordering exactly the available stock is rejected (failures 1–3)

- All three failures order **exactly** the stock that is left: 5 of 5, 1 of 1, 2 of the
  remaining 2. Their neighbours pass: one less (BV-Q4 4 of 5, BV-K3 1 of 2, BV-K4 1 of 2)
  is accepted and one more (BV-Q6 6 of 5, BV-K6 3 of 2) is rejected as expected.
- R-O5 says "Ordering exactly the available stock is permitted". The original code rejects
  it, which points to `quantity >= self.stock[sku]` in `place` (`bookstore/orders.py`,
  line 13) where the requirement needs `quantity > self.stock[sku]`.
- The rejected orders do not change stock or orders, so R-O6 is not violated; only the
  boundary is wrong.

### Defect 2 – a SHIPPED order can be cancelled (failure 4)

- R-O8 says only PLACED orders can be cancelled, and R-O11 says SHIPPED is terminal. The
  original code accepts `cancel` on a SHIPPED order, changes its status to CANCELLED and
  returns its quantity to stock (3 → 5), although the goods were already shipped.
- This points to `if order['status'] == 'CANCELLED'` in `cancel` (`bookstore/orders.py`,
  line 29), which rejects only CANCELLED orders. `ship` uses the correct check
  `order['status'] != 'PLACED'` (line 23).
- The other invalid transitions pass: ship SHIPPED (ST-I4), ship CANCELLED (ST-I7), cancel
  CANCELLED (ST-I8, stock is restored only once) and place on an existing ID (ST-I3, ST-I6,
  ST-I9).

### Other results

- No failures for quantity ≤ 0, unit price ≤ 0, unknown SKU (`ValueError`, not `KeyError`),
  duplicate order IDs, unknown order IDs (`KeyError`, ST-I1, ST-I2, ST-M4), stored totals
  with pricing flags (EP-4 … EP-7) or the multi-order cases (ST-M1 … ST-M3).
- The starter suite does not detect either defect: its only orders test places 2 of 5 units
  and checks the stock.

## Check of the tests themselves

To make sure the 4 failures come from the code and not from mistakes in the tests, the same
test files were also run once against a temporary copy of `bookstore/` (outside the
repository) with the two suspected lines changed as described above and the pricing threshold
changed to `>= 10000`. All 105 tests passed on that copy. That copy is not part of the project;
the real fixes are planned as separate commits on 15 Dec.

No code in `bookstore/` was changed in this step.
