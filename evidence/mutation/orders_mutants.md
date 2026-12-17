# Phase B – Orders mutants M5–M8 (design)

Prepared by Beşir (member B) on 17 Dec 2026. Mutants M1–M4 (pricing) belong to member A.
The mutants are run against the starter and the extended suite on 18 Dec; this file contains
the design and **predictions**, not results.

## Baseline

- Code: corrected implementation at commit `56abb46` (fixes D-O1, D-O2 and D-P1 included).
- Extended suite: 107 tests (starter 2, pricing 58, orders 47), all passing on the baseline.
- Starter suite: `tests/test_starter.py`, 2 tests, all passing on the baseline.

## Mutants

Each mutant changes one operator in `bookstore/orders.py`. They are applied one at a time, always
starting from the baseline. The exact lines are in `orders_mutants.json`.

| ID | Line | Operator | Original expression | Modified expression |
|---|---|---|---|---|
| M5 | 14 (`place`) | relational `>` → `>=` | `quantity > self.stock[sku]` | `quantity >= self.stock[sku]` |
| M6 | 30 (`cancel`) | relational `!=` → `==` | `order['status'] != 'PLACED'` | `order['status'] == 'PLACED'` |
| M7 | 12 (`place`) | Boolean, first `or` → `and` | `sku not in self.stock or quantity <= 0 or unit_price <= 0` | `sku not in self.stock and quantity <= 0 or unit_price <= 0` |
| M8 | 12 (`place`) | Boolean, second `or` → `and` | `sku not in self.stock or quantity <= 0 or unit_price <= 0` | `sku not in self.stock or quantity <= 0 and unit_price <= 0` |

In Python `and` binds tighter than `or`, so M7 means `(unknown SKU and quantity <= 0) or
unit_price <= 0`, and M8 means `unknown SKU or (quantity <= 0 and unit_price <= 0)`.

## Why these four

| ID | Fault it represents | Requirement broken |
|---|---|---|
| M5 | Off-by-one at the stock limit. It brings back defect D-O1, so it also checks that our suite would notice if that defect returned. | R-O5 |
| M6 | Inverted guard: PLACED orders cannot be cancelled, while SHIPPED and CANCELLED ones can. | R-O8, R-O10, R-O11 |
| M7 | An unknown SKU alone is no longer rejected by this check, and neither is an invalid quantity alone. | R-O2, R-O3 |
| M8 | An invalid quantity alone or an invalid price alone is no longer rejected by this check. | R-O3, R-O4 |

M7 and M8 share line 12 because it contains the only compound Boolean condition in `orders.py`.
They are distinct mutants: an unknown SKU is still rejected correctly by M8 but not by M7, and
a unit price of 0 is still rejected by M7 but not by M8.

## Validity check

`check_orders_mutants.py` builds each mutant in memory and compares it with the baseline on one
probe. Output: `orders_mutants_check.txt`.

| ID | Probe (new store, 5 units of A) | Baseline | Mutant |
|---|---|---|---|
| M5 | `place('O1','A',5,2000)` | PLACED, stock 0 | `ValueError`, stock 5 |
| M6 | `place('O1','A',2,2000)`, `cancel('O1')` | CANCELLED, stock 5 | `ValueError`, PLACED, stock 3 |
| M7 | `place('O1','Z',1,2000)` | `ValueError` | `KeyError` |
| M8 | `place('O1','A',1,0)` | `ValueError`, stock 5 | PLACED, stock 4 |

All four compile and behave differently from the baseline on an input inside the spec scope. None
of them is invalid or equivalent, so all four count in the mutation score.

## Predictions (to be compared with the results on 18 Dec)

| ID | Starter suite | Extended suite | Tests expected to fail |
|---|---|---|---|
| M5 | survives | killed | BV-Q5, BV-K2, BV-K5 |
| M6 | survives | killed | ST-V3, ST-I5, ST-I7, ST-I8, EP-I0c, ST-M1, ST-M3 |
| M7 | survives | killed | EP-A0a, BV-Q2, EP-I1b, ST-M4 |
| M8 | survives | killed | BV-Q2, BV-U2, EP-I1b, ST-M4 |

- The starter suite places only one order (2 of 5 units, price 2,000). It executes lines 12 and
  14 but with an input for which M5, M7 and M8 give the same result as the baseline. It never
  calls `cancel`, so it does not reach M6.
- A quantity of −1 (BV-Q1) is not expected to kill M7 or M8. The subtotal is negative, so
  pricing still raises `ValueError`. Only quantity 0 shows that the check is missing.

## Rules for the runs

- One mutant at a time; restore the baseline after each run and check that
  `git diff -- bookstore` is empty.
- Mutated code is never committed.
