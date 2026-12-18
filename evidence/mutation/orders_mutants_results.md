# Phase B – Orders mutants M5–M8: results

Run by Beşir (member B) on 18 Dec 2026. Design and predictions: `orders_mutants.md`.
Pricing mutants M1–M4 (member A) and the combined mutation score (19 Dec) are not part of this
file.

## Setup

| Item | Value |
|---|---|
| Baseline code and tests | commit `6660d5d` (corrected implementation, fixes D-O1, D-O2, D-P1) |
| Starter suite | `tests/test_starter.py`, 2 tests |
| Extended suite | `tests/`, 107 tests (starter 2 + pricing 58 + orders 47) |
| Environment | Python 3.12.10, pytest 8.4.2, Windows 11 (`../phaseB_original/environment_besir.txt`) |
| Command | `python evidence/mutation/run_mutants.py evidence/mutation/orders_mutants.json` |

`run_mutants.py` exports `bookstore/` and `tests/` of the commit into a new temporary folder for
every run, changes the one mutated line there and runs pytest. So each mutant starts from the
baseline, only one mutant is active at a time, and the working tree is never changed
(`git diff -- bookstore tests` was empty after the run). Classification: pytest exit code 1 →
killed, 0 → survived, other → invalid, more than 60 s → timeout.

Outputs: console summary `orders_mutants_run.txt`, full pytest output of every run
`runs/<ID>_<suite>.txt`, machine-readable results `orders_mutants_results.json`.

Baseline: starter suite 2 passed, extended suite 107 passed (`runs/baseline_*.txt`).

## Results

| ID | File:line | Original → modified | Starter suite | Extended suite | Failed tests (extended) |
|---|---|---|---|---|---|
| M5 | orders.py:14 | `quantity > self.stock[sku]` → `quantity >= self.stock[sku]` | survived (2/2 passed) | **killed** | 3 / 107 |
| M6 | orders.py:30 | `order['status'] != 'PLACED'` → `order['status'] == 'PLACED'` | survived (2/2 passed) | **killed** | 7 / 107 |
| M7 | orders.py:12 | first `or` → `and` | survived (2/2 passed) | **killed** | 4 / 107 |
| M8 | orders.py:12 | second `or` → `and` | survived (2/2 passed) | **killed** | 4 / 107 |

No mutant was invalid, timed out or equivalent (validity check from 17 Dec:
`orders_mutants_check.txt`).

## Tests that kill each mutant

| ID | Killing tests (design ID – test function) | How the test fails |
|---|---|---|
| M5 | BV-Q5, BV-K2 – `test_place_valid_boundaries`; BV-K5 – `test_second_order_within_remaining_stock` | `ValueError: insufficient stock` when ordering exactly the stock left |
| M6 | ST-V3 – `test_cancel_placed_order_restores_stock`; ST-M1 – `test_cancel_restores_only_its_own_quantity`; ST-M3 – `test_ship_one_cancel_other`; EP-I0c – `test_duplicate_id_of_cancelled_order` | `ValueError` when a PLACED order is cancelled |
| | ST-I5 – `test_shipped_is_terminal`; ST-I7, ST-I8 – `test_cancelled_is_terminal` | ST-I5: cancelling a SHIPPED order is accepted (`DID NOT RAISE`). ST-I7, ST-I8: the setup step `cancel` on a PLACED order raises `ValueError` |
| M7 | EP-A0a – `test_unknown_sku_raises_value_error` | `KeyError: 'Z'` instead of `ValueError` |
| | BV-Q2 – `test_place_invalid_boundaries`; EP-I1b – `test_id_of_rejected_order_is_still_free`; ST-M4 – `test_rejected_order_is_unknown_for_ship` | quantity 0 is accepted (`DID NOT RAISE`) |
| M8 | BV-Q2, BV-U2 – `test_place_invalid_boundaries`; EP-I1b; ST-M4 | quantity 0 or unit price 0 is accepted (`DID NOT RAISE`) |

All failing tests are in `tests/test_orders.py`; no pricing test failed for any orders mutant.

## Comparison with the predictions of 17 Dec

The outcome (starter: survived, extended: killed) and the list of killing tests match the
prediction in `orders_mutants.md` for all four mutants. As predicted, BV-Q1 (quantity −1) and
BV-U1 (price −1) did not kill M7 or M8: the negative subtotal is still rejected by pricing.
Only the zero values show that the check in `place` is missing.

## Orders-only mutation score (input for 19 Dec)

Mutation score = killed / (killed + non-equivalent survived) × 100. Equivalent, invalid and
timeout: 0.

| Suite | Killed | Survived | Score for M5–M8 |
|---|---|---|---|
| Starter | 0 | 4 | 0 / 4 = **0 %** |
| Extended | 4 | 0 | 4 / 4 = **100 %** |

The starter suite executes lines 12 and 14 (its coverage of `orders.py` is 55.6 % of statements,
`../coverage/coverage_analysis.md`), but its single order uses values far from every boundary,
so M5, M7 and M8 survive although their lines run. It never calls `cancel`, so M6 is not even
reached. The combined score with M1–M4 is calculated together on 19 Dec.
