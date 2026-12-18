# Phase B – Pricing mutants M1–M4 (design)

Prepared by Alihan (member A). Planned for 17 Dec 2026, written on 18 Dec 2026 as a catch-up,
**before** any mutant was run. This file contains the design and **predictions**, not results.
Mutants M5–M8 (orders) belong to member B (`orders_mutants.md`).

## Baseline

- Code: corrected implementation at commit `e894296` (fixes D-P1, D-O1 and D-O2 included).
- Extended suite: 107 tests (starter 2, pricing 58, orders 47), all passing on the baseline.
- Starter suite: `tests/test_starter.py`, 2 tests, all passing on the baseline.

## Mutants

Each mutant changes one token in `bookstore/pricing.py`. They are applied one at a time, always
starting from the baseline. The exact lines are in `pricing_mutants.json`.

| ID | Line | Operator | Original expression | Modified expression |
|---|---|---|---|---|
| M1 | 4 (`discount_rate`) | relational `>=` → `>` | `premium and subtotal >= 10000` | `premium and subtotal > 10000` |
| M2 | 16 (`shipping_fee`) | relational `>=` → `>` | `subtotal >= 15000` | `subtotal > 15000` |
| M3 | 19 (`shipping_fee`) | constant `500` → `1000` | `return 500` | `return 1000` |
| M4 | 22 (`shipping_fee`) | constant `1000` → `1500` | `return 1000` | `return 1500` |

## Why these four

| ID | Fault it represents | Requirement broken |
|---|---|---|
| M1 | Off-by-one at the premium threshold. It brings back defect D-P1, so it also checks that our suite would notice if that defect returned. | R-P2 |
| M2 | Off-by-one at the free-shipping threshold: an order of exactly 15,000 pays shipping. | R-P4 |
| M3 | Wrong fee constant: premium customers below 15,000 lose their reduced shipping fee. | R-P5 |
| M4 | Wrong fee constant: standard shipping (not premium, not express) costs the express price. | R-P5 |

M1 and M2 attack the two thresholds of the spec ("at least" 10,000 and 15,000). M3 and M4 attack
two of the three fee constants of R-P5. Together they cover both functions with a decision.
`order_total` is reached through both functions, so its tests can kill all four mutants.

## Validity check

`check_pricing_mutants.py` builds each mutant in memory and compares it with the baseline on one
probe call. Output: `pricing_mutants_check.txt`.

| ID | Probe | Baseline | Mutant |
|---|---|---|---|
| M1 | `discount_rate(10000, True, False)` | 15 | 10 |
| M2 | `shipping_fee(15000, False, False)` | 0 | 1000 |
| M3 | `shipping_fee(14999, True, False)` | 500 | 1000 |
| M4 | `shipping_fee(14999, False, False)` | 1000 | 1500 |

All four compile and behave differently from the baseline on an input inside the spec scope. None
of them is invalid or equivalent, so all four count in the mutation score.

## Predictions (to be compared with the results)

Derived by hand from the test parameters in `tests/test_pricing.py`, `tests/test_orders.py` and
`tests/test_starter.py`.

| ID | Starter suite | Extended suite | Tests expected to fail (extended) |
|---|---|---|---|
| M1 | survives | killed (5) | BV-D5, BV-D8, BV-T5, DC1, DC2 – the same 5 tests that failed on the original code (D-P1) |
| M2 | survives | killed (9) | BV-S4, BV-S7, BV-S9, BV-T8, BV-T9, SC1, SC2, SC3, SC4 |
| M3 | survives | killed (8) | pricing: BV-S6, BV-T3, BV-T4, BV-T5, BV-T6, SC5, SC6; orders: EP-6 |
| M4 | **killed** (1 of 2) | killed (17) | starter: `test_standard_shipping`; pricing: BV-S2, BV-S3, BV-T2, BV-T10, EP-5, SC8; orders: BV-Q3, BV-Q4, BV-Q5, BV-U3, BV-K2, BV-K3, BV-K4, BV-K5, EP-4, EP-8 |

- The starter suite calls `shipping_fee(5000, False, False)` only, and `place` without checking
  the total. That call reaches line 22, so it should kill M4. It never calls `discount_rate`
  directly and never uses premium or a subtotal at a threshold, so M1, M2 and M3 survive.
- Orders tests use `PRICE = 2000`, so no orders test has a subtotal of exactly 10,000 or 15,000:
  they cannot kill M1 or M2. Every orders test that checks the total of a standard order below
  15,000 pays 1,000 shipping, so all of them should kill M4.

## Rules for the runs

- One mutant at a time, in a fresh copy of the committed code (`run_mutants.py`); the working
  tree is never changed. Afterwards `git diff -- bookstore tests` must be empty.
- Mutated code is never committed.
