# Phase B – Mutation score, survivors and comparison with coverage (M1–M8)

Joint step of 19 Dec 2026, prepared by Beşir (member B) from the separate runs of member A
(`pricing_mutants_results.md`, M1–M4) and member B (`orders_mutants_results.md`, M5–M8).

## 1. Repeat of the experiment with all eight mutants

All eight mutants were run again together, on one machine and one commit, with the same runner:

| Item | Value |
|---|---|
| Code and tests | commit `a7c062d` (corrected implementation; 107 tests) |
| Environment | Python 3.12.10, pytest 8.4.2, Windows 11 (`../phaseB_original/environment_besir.txt`) |
| Mutant list | `all_mutants.json` (M1–M4 from `pricing_mutants.json`, M5–M8 from `orders_mutants.json`, unchanged) |
| Command | `python evidence/mutation/run_mutants.py evidence/mutation/all_mutants.json evidence/mutation/runs_all` |
| Output | `all_mutants_run.txt`, `all_mutants_results.json`, `runs_all/` |

Baseline: starter suite 2 passed, extended suite 107 passed.

| ID | File:line | Operator | Starter suite | Extended suite | Failed tests (extended) |
|---|---|---|---|---|---|
| M1 | pricing.py:4 | relational `>=` → `>` | survived | killed | 5 / 107 |
| M2 | pricing.py:16 | relational `>=` → `>` | survived | killed | 9 / 107 |
| M3 | pricing.py:19 | constant 500 → 1000 | survived | killed | 8 / 107 |
| M4 | pricing.py:22 | constant 1000 → 1500 | **killed** | killed | 20 / 107 |
| M5 | orders.py:14 | relational `>` → `>=` | survived | killed | 3 / 107 |
| M6 | orders.py:30 | relational `!=` → `==` | survived | killed | 7 / 107 |
| M7 | orders.py:12 | Boolean, first `or` → `and` | survived | killed | 4 / 107 |
| M8 | orders.py:12 | Boolean, second `or` → `and` | survived | killed | 4 / 107 |

The outcome and the number of failing tests are the same as in the separate runs of 18 Dec
(M1–M4 on macOS by member A, M5–M8 on Windows by member B), so the results do not depend on the
machine or on the order in which the mutants were run.

## 2. Mutation score

Mutation score = killed / (killed + non-equivalent survived) × 100.
Equivalent: 0, invalid: 0, timeout: 0 (validity checks `pricing_mutants_check.txt`,
`orders_mutants_check.txt`), so all eight mutants count.

| Suite | Killed | Non-equivalent survived | Mutation score |
|---|---|---|---|
| Starter (2 tests) | 1 (M4) | 7 (M1, M2, M3, M5, M6, M7, M8) | 1 / 8 = **12.5 %** |
| Extended (107 tests) | 8 | 0 | 8 / 8 = **100 %** |

Per area: pricing 1/4 (25 %) → 4/4 (100 %); orders 0/4 (0 %) → 4/4 (100 %).

## 3. Surviving mutants and additional tests

**Extended suite:** no mutant of M1–M8 survives, so no additional test was needed for this set.

**Starter suite:** the seven survivors are each killed by tests of the extended suite that were
derived from the Phase A designs before the mutants existed (full lists in the two result files):

| Survivor | Missing in the starter suite | Killed in the extended suite by (examples) |
|---|---|---|
| M1 | premium order at subtotal 10,000 | BV-D5, BV-T5, DC2 |
| M2 | subtotal 15,000 | BV-S4, BV-T8, SC1 |
| M3 | any premium shipping below 15,000 | BV-S6, BV-T3, orders EP-6 |
| M5 | ordering exactly the stock left | BV-Q5, BV-K2, BV-K5 |
| M6 | any call of `cancel` | ST-V3, ST-I5, ST-M1 |
| M7 | unknown SKU, quantity 0 | EP-A0a, BV-Q2 |
| M8 | quantity 0, unit price 0 | BV-Q2, BV-U2 |

Because all hand-made mutants were killed, we also ran an automatic sweep to look for survivors
that the eight mutants might miss (section 4).

## 4. Supplementary sweep (not part of the score above)

`sweep_mutants.py` generates every single change of a fixed operator list (relational, Boolean,
arithmetic, integer constant ±1 and 0, `return` value → `None`) for every code line of
`orders.py` and `pricing.py`, and runs the extended suite on each. Same commit and environment as
section 1. Output: `sweep_mutants_run.txt`.

| Generated | Killed | Survived | Invalid / timeout |
|---|---|---|---|
| 71 | 70 | 1 | 0 |

The only survivor:

| File:line | Original → modified | Equivalent? |
|---|---|---|
| orders.py:20 | `return total` → `return None` | **No.** `place` returns a different value, so the mutant is not equivalent. |

Why no test was added: the spec requires that a successful order **stores** its calculated total
(R-O7), which every successful `place` test checks via `orders[id]['total']`. It does not say that
`place` returns anything. A test for the return value would use the implementation as the oracle,
which the brief tells us not to do. This gap was already described on 16 Dec
(`../coverage/orders_gap_analysis.md`, section 4.2). We report the mutant as a non-equivalent
survivor and do not count it as equivalent. If the return value were added to the requirements,
one assertion (`assert shop.place(...) == shop.orders[id]['total']`) would kill it.

An earlier gap of the same kind was found and closed during the coverage analysis: swapping the
`coupon` and `express` arguments in `place` survived the 105-test suite and is killed by the
targeted tests EP-8 and EP-9 (`../coverage/orders_gap_analysis.md`, section 2). In the sweep, the
remaining 70 mutants are all killed by the current 107 tests.

## 5. Coverage compared with mutation score

Coverage numbers from `../coverage/coverage_analysis.md` (member A) and
`../coverage/orders_gap_analysis.md` (member B).

| Suite | Statement coverage | Branch coverage | Mutation score (M1–M8) |
|---|---|---|---|
| Starter | 30 / 50 = 60.0 % | 11 / 26 = 42.3 % | 1 / 8 = 12.5 % |
| Extended | 50 / 50 = 100 % | 26 / 26 = 100 % | 8 / 8 = 100 % |

1. **Executing a line is not detecting a fault on it.** The starter suite executes the mutated
   line of six of the eight mutants (pricing lines 4, 16, 22; orders lines 12 and 14 – only
   pricing line 19 and orders line 30 are never reached), but it kills only one of those six
   (M4). Its single pricing call (subtotal 5,000) and single order (2 of 5 units, price 2,000)
   are far from every boundary, so `>=` and `>`, or `or` and `and`, give the same result. M4 is
   killed only because the test asserts the exact value that M4 changes.
2. **Coverage measures what runs, mutation score measures what is checked.** Statement coverage
   of the starter suite (60 %) is almost five times its mutation score (12.5 %).
3. **100 % coverage did not guarantee fault detection.** Three experiments with 100 % statement
   and branch coverage still missed a fault:
   - the extended suite without the 9 exact-boundary tests on the original code: 100 % coverage,
     the three real defects D-P1, D-O1, D-O2 undetected (`../coverage/coverage_analysis.md`);
   - the swapped `coupon`/`express` arguments: 100 % coverage, undetected until EP-8 and EP-9;
   - `return total` → `return None`: covered line, mutant survives (section 4).
4. **The 100 % mutation score has limits as well.** It holds for eight mutants that we chose
   ourselves, mostly at boundaries and transitions that our designs already targeted. The sweep
   (70 of 71 killed) is a less biased check and supports the result, but neither number shows
   that the code is free of defects.

The tests that were most effective in both measurements are the exact-boundary values from BVA
(10,000, 15,000, quantity = stock, quantity 0, price 0) and the invalid transitions from the
state-transition table: they killed M1, M2, M5, M6, M7 and M8 and found all three real defects.
