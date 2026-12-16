# Phase B – Statement and branch coverage before and after extending the suite

Recorded by Alihan (member A) on 16 Dec 2026.
Environment: Python 3.12.13 (uv-managed), pytest 8.4.2, pytest-cov 7.1.0, macOS
(`evidence/baseline/environment.txt`).

## Setup

Both measurements use the **corrected** code (commit `4ade4e3`, after fixes D-P1, D-O1 and D-O2).
The fixes change only relational operators, so the statement and branch structure is the same as
in the original code. The starter run below gives the same counts as the original-code baseline in
`evidence/baseline/coverage.txt`.

| Run | Suite | Command (one line, project root) | Output |
|---|---|---|---|
| Before | starter only (`tests/test_starter.py`, 2 tests) | `python -m pytest tests/test_starter.py --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | `before_starter_term.txt`, `before_starter_coverage.xml` |
| After | extended (starter + pricing + orders, 105 tests) | `python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | `after_extended_term.txt`, `after_extended_coverage.xml` |

`coverage.xml` was renamed after each run (`coverage.xml` itself is in `.gitignore`).

## Calculation

The counts come from the root element of each `coverage.xml` (`lines-valid`, `lines-covered`,
`branches-valid`, `branches-covered`) and agree with the terminal tables.

- Statement coverage = covered statements / all statements × 100
- Branch coverage = covered branch outcomes / all branch outcomes × 100
- The terminal "Cover" column is a **combined** value:
  (covered statements + covered branch outcomes) / (statements + branch outcomes). It is neither
  of the two metrics above.

### Before (starter suite)

| File | Statements | Statement cov. | Branch outcomes | Branch cov. | Combined ("Cover") |
|---|---|---|---|---|---|
| `pricing.py` | 15 / 23 | **65.2 %** | 8 / 16 | **50.0 %** | (15+8)/(23+16) = 23/39 = 59 % |
| `orders.py` | 15 / 27 | **55.6 %** | 3 / 10 | **30.0 %** | (15+3)/(27+10) = 18/37 = 49 % |
| **Total** | 30 / 50 | **60.0 %** | 11 / 26 | **42.3 %** | (30+11)/(50+26) = 41/76 = 54 % |

The terminal reports 54 %, but statement coverage is 60.0 % and branch coverage is 42.3 %.

### After (extended suite)

| File | Statements | Statement cov. | Branch outcomes | Branch cov. | Combined |
|---|---|---|---|---|---|
| `pricing.py` | 23 / 23 | **100 %** | 16 / 16 | **100 %** | 100 % |
| `orders.py` | 27 / 27 | **100 %** | 10 / 10 | **100 %** | 100 % |
| **Total** | 50 / 50 | **100 %** | 26 / 26 | **100 %** | 100 % |

## Statements and branch outcomes missed by the starter suite

Taken from `missing-branches` / `condition-coverage` in `before_starter_coverage.xml`.
"Covered by" lists extended-suite tests that execute the missed outcome (examples, not complete).

| File:line | Decision | Missed outcome | Missed statement | Covered by (extended suite) |
|---|---|---|---|---|
| pricing.py:2 | `subtotal < 0` (discount_rate) | True | 3 (`raise ValueError`) | `test_discount_rate_rejects_last_negative_value` (BV-D1), `test_discount_rate_rejects_representative_negative` |
| pricing.py:4 | `premium and subtotal >= 10000` | True | 5 (`return 15`) | BV-D5, BV-D6, DC1/DR1, DC2/DR1 |
| pricing.py:6 | `premium` | True | 7 (`return 10`) | BV-D3, BV-D4 |
| pricing.py:8 | `coupon` | True | 9 (`return 5`) | BV-D7, DC3/DR3 |
| pricing.py:14 | `subtotal < 0` (shipping_fee) | True | 15 (`raise ValueError`) | `test_shipping_fee_rejects_last_negative_value`, `test_shipping_negative_subtotal_ignores_flags` |
| pricing.py:16 | `subtotal >= 15000` | True | 17 (`return 0`) | BV-S4, BV-S5, SC3/SR1, SC4/SR1 |
| pricing.py:18 | `premium` | True | 19 (`return 500`) | BV-S6 |
| pricing.py:20 | `express` | True | 21 (`return 1500`) | BV-S8 |
| orders.py:10 | `order_id in self.orders` | True | 11 (`raise` duplicate) | `test_duplicate_id_same_data`, `test_duplicate_id_of_cancelled_order` |
| orders.py:12 | `sku not in stock or quantity <= 0 or unit_price <= 0` | True | 13 (`raise` invalid) | BV-Q1, BV-Q2, BV-U1, BV-U2, `test_unknown_sku_raises_value_error` |
| orders.py:14 | `quantity > self.stock[sku]` | True | 15 (`raise` insufficient) | BV-Q6, BV-K1, EP-2 |
| orders.py:24 | `status != 'PLACED'` (ship) | True and False | 25, 26 (ship never called) | state-transition tests (ST-…, `test_shipped_is_terminal`) |
| orders.py:30 | `status != 'PLACED'` (cancel) | True and False | 31, 32, 33 (cancel never called) | state-transition tests (ST-…, `test_shipped_is_terminal`) |

The starter suite only follows the "happy path": in `pricing.py` every decision went False
(the last `return` of each function), and in `orders.py` `ship` and `cancel` were never called.
The extended suite was designed with EP/BVA, decision tables and the state-transition table, and it
reaches every missed outcome. No extra tests were needed only for coverage.

## Remaining gaps

None that `coverage.py` can measure: 0 missed statements and 0 partial branches. Limits that the
100 % figure does not show:

1. **Branch coverage is not condition coverage.** `orders.py:12` has three conditions joined by
   `or`, and `pricing.py:4` has two joined by `and`. coverage.py counts each line as one decision
   with two outcomes. We checked the tests by hand: every sub-condition of line 12 is made True on
   its own (unknown SKU, BV-Q2 quantity 0, BV-U2 price 0). For line 4, both "premium False with
   subtotal ≥ 10,000" (BV-D7) and "premium True below 10,000" (BV-D4) occur. The tool does not
   report this, so it does not appear in the percentages.
2. **Coverage does not check the boundary value.** Experiment
   (`original_code_without_boundary_tests_term.txt`): the **original, defective** code (`208ca76`)
   was run with the extended suite, deselecting only the 9 tests that failed on 14 Dec (pricing:
   BV-D5, BV-D8, BV-T5, DC1/DR1, DC2/DR1; orders: BV-Q5, BV-K2, BV-K5, ST-I5).
   Result: **96 passed, 0 failed, statement coverage 100 %, branch coverage 100 %**, and all three
   defects are still present. Neighbouring values (e.g. 9,999 and 10,001) already take both outcomes of
   `subtotal > 10000`. Only the exact boundary value 10,000 tells `>` and `>=` apart. That test
   comes from BVA, not from the coverage report.
3. **Coverage does not check assertions.** A statement counts as covered when it runs, even if no
   test checks its result. Test quality in this sense is measured with the mutation experiment
   (17–19 Dec).
4. Only the `bookstore` package is measured; test code is not part of the percentages.

(The experiment was run in a temporary copy: `git archive 208ca76 bookstore` plus the current
`tests/` folder, so the working tree was not changed. The same `.venv` interpreter was used. The
`rootdir` in the output is therefore the temporary folder.)
