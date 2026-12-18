# Phase B – Pricing mutants M1–M4: results

Run by Alihan (member A) on 18 Dec 2026. Design and predictions: `pricing_mutants.md`.
Orders mutants M5–M8 (member B): `orders_mutants_results.md`. The combined mutation score
(M1–M8) is calculated together on 19 Dec and is not part of this file.

## Setup

| Item | Value |
|---|---|
| Baseline code and tests | commit `c7adc25` (corrected implementation, fixes D-P1, D-O1, D-O2) |
| Starter suite | `tests/test_starter.py`, 2 tests |
| Extended suite | `tests/`, 107 tests (starter 2 + pricing 58 + orders 47) |
| Environment | Python 3.12.13 (uv-managed), pytest 8.4.2, macOS 26.2 (`../baseline/environment.txt`) |
| Command | `python evidence/mutation/run_mutants.py evidence/mutation/pricing_mutants.json evidence/mutation/runs_pricing` |

Same runner as for M5–M8 (`run_mutants.py`, see `orders_mutants_results.md`): every run uses a
fresh export of `bookstore/` and `tests/` from the commit with only the one mutated line changed,
so only one mutant is active at a time and the working tree is never changed
(`git diff -- bookstore tests` was empty after the run). The only change to the runner is an
optional second argument for the log folder, so that the pricing baseline logs go to
`runs_pricing/` and do not overwrite `runs/baseline_*.txt` of the orders run.

Outputs: console summary `pricing_mutants_run.txt`, full pytest output of every run
`runs_pricing/<ID>_<suite>.txt`, machine-readable results `pricing_mutants_results.json`.

Baseline: starter suite 2 passed, extended suite 107 passed (`runs_pricing/baseline_*.txt`).

## Results

| ID | File:line | Original → modified | Starter suite | Extended suite | Failed tests (extended) |
|---|---|---|---|---|---|
| M1 | pricing.py:4 | `subtotal >= 10000` → `subtotal > 10000` | survived (2/2 passed) | **killed** | 5 / 107 |
| M2 | pricing.py:16 | `subtotal >= 15000` → `subtotal > 15000` | survived (2/2 passed) | **killed** | 9 / 107 |
| M3 | pricing.py:19 | `return 500` → `return 1000` | survived (2/2 passed) | **killed** | 8 / 107 |
| M4 | pricing.py:22 | `return 1000` → `return 1500` | **killed** (1/2 failed) | **killed** | 20 / 107 |

No mutant was invalid, timed out or equivalent (validity check: `pricing_mutants_check.txt`).

## Tests that kill each mutant

| ID | Killing tests (design ID – test function) | How the test fails |
|---|---|---|
| M1 | BV-D5, BV-D8 – `test_discount_rate_boundaries`; DC1, DC2 – `test_discount_decision_table` | rate 10 instead of 15 for premium at subtotal 10,000 |
| | BV-T5 – `test_order_total_boundaries` | total 9,500 instead of 9,000 |
| M2 | BV-S4, BV-S7, BV-S9 – `test_shipping_fee_boundaries`; SC1–SC4 – `test_shipping_decision_table` | shipping 1,000 / 500 / 1,500 instead of 0 at subtotal 15,000 |
| | BV-T8, BV-T9 – `test_order_total_boundaries` | total includes shipping at subtotal 15,000 |
| M3 | BV-S6 – `test_shipping_fee_boundaries`; SC5, SC6 – `test_shipping_decision_table` | premium shipping 1,000 instead of 500 |
| | BV-T3, BV-T4, BV-T5, BV-T6 – `test_order_total_boundaries` | premium total 500 too high |
| | orders EP-6 – `test_place_representative_valid` | stored total 11,200 instead of 10,700 |
| M4 | starter – `test_standard_shipping` | `shipping_fee(5000, False, False)` returns 1,500 |
| | BV-S2, BV-S3 – `test_shipping_fee_boundaries`; SC8 – `test_shipping_decision_table`; EP-5 – `test_representative_partition_values` | standard shipping 1,500 instead of 1,000 |
| | BV-T2, BV-T10 – `test_order_total_boundaries` | total 500 too high |
| | orders BV-Q3, BV-Q4, BV-Q5, BV-U3, BV-K2, BV-K3 – `test_place_valid_boundaries`; BV-K4, BV-K5 – `test_second_order_within_remaining_stock`; EP-4, EP-8 – `test_place_representative_valid`; EP-I0b – `test_duplicate_id_different_data_keeps_first_order`; EP-I1b – `test_id_of_rejected_order_is_still_free`; EP-A1a – `test_order_changes_only_its_own_sku` | stored order total 500 too high (e.g. 3,500 instead of 3,000) |

## Comparison with the predictions

- **Outcomes:** starter and extended outcomes match the prediction for all four mutants (M1–M3
  survive the starter suite, M4 is killed by it; all four are killed by the extended suite).
- **Killing tests, M1–M3:** match the prediction exactly (5, 9 and 8 tests). M1 is killed by the
  same 5 tests that failed on the original code because of D-P1
  (`../phaseB_original/pricing_failures.md`), so the suite would catch that defect if it returned.
- **Killing tests, M4:** 20 instead of the predicted 17. The prediction missed three orders tests
  that are not parametrized and that also check the stored total of a standard order with
  `assert_placed`: EP-I0b, EP-I1b and EP-A1a. Each of them places 1 × 2,000 with standard
  shipping, so the total becomes 3,500 instead of 3,000. The other 17 predicted tests all failed.

## Pricing-only mutation score (input for 19 Dec)

Mutation score = killed / (killed + non-equivalent survived) × 100. Equivalent, invalid and
timeout: 0.

| Suite | Killed | Survived | Score for M1–M4 |
|---|---|---|---|
| Starter | 1 | 3 | 1 / 4 = **25 %** |
| Extended | 4 | 0 | 4 / 4 = **100 %** |

The starter suite executes lines 4, 16 and 22 of `pricing.py` (`../coverage/before_starter_term.txt`
lists only lines 3, 5, 7, 9, 15, 17, 19 and 21 as missing), yet M1 and M2 survive: its only
pricing call uses subtotal 5,000, far from both thresholds, so `>=` and `>` give the same result.
Line 19 is never executed, so M3 cannot be detected. M4 is the only mutant on a line whose
**value** the starter suite checks (`shipping_fee(5000, False, False) == 1000`), so it is the
only one killed. Executing a line is not enough to detect a fault on it; the input must make the
mutant behave differently and the test must assert on that behaviour.
