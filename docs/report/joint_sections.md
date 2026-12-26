# Report draft – Joint sections

Draft of 26 Dec 2026, prepared on member B's side. **Both members must review it before it goes into the final
report.** Items marked **[TEAM]** need information or a decision from the team.

## Cover data [TEAM]

| | Member A | Member B |
|---|---|---|
| Name | Alihan [surname] | Beşir Seçilmiş |
| Student ID | [ID] | [ID] |
| Area | `pricing.py`, coverage, CI | `orders.py`, coverage gaps, flaky-test investigation |

Repository: https://github.com/Alihanesentas/bookstore_project

## Setup and baseline

The original starter code is commit `208ca76`. On this code the two starter tests passed. Statement
coverage was 60.0 % (30/50) and branch coverage 42.3 % (11/26); the terminal shows the combined value 54 %.

**Tool failure:** on member A's machine the Homebrew build of Python 3.12 returned an empty macOS
version, so `python3.12 -m venv` could not install pip. We used a uv-managed Python 3.12.13 instead
(`evidence/baseline/setup_troubleshooting.md`). Member B used Python 3.12.10 on Windows with the normal
setup. CI uses Python 3.12 on Ubuntu. The results were the same on all three systems.

## Traceability

The final suite has 107 tests: 58 pricing, 47 orders and the 2 starter tests. They cover all 19
requirements (R-P1 to R-P7, R-O1 to R-O12). No requirement is without a test and no test is without a
requirement. The requirement ID is part of the test ID or docstring, and the full table is generated from
the suite (`docs/traceability/traceability.md`).

## Coverage

Statement and branch coverage were calculated separately from the counts in `coverage.xml`, on the
corrected code. The fixes did not change the number of statements or branches.

| Suite | File | Statements | Branch outcomes |
|---|---|---|---|
| Starter (2 tests) | `pricing.py` | 15/23 = 65.2 % | 8/16 = 50.0 % |
| | `orders.py` | 15/27 = 55.6 % | 3/10 = 30.0 % |
| | **Total** | **30/50 = 60.0 %** | **11/26 = 42.3 %** |
| Extended (105 and 107 tests) | `pricing.py` | 23/23 = 100 % | 16/16 = 100 % |
| | `orders.py` | 27/27 = 100 % | 10/10 = 100 % |
| | **Total** | **50/50 = 100 %** | **26/26 = 100 %** |

**Missed by the starter suite:** every `raise` statement, all discounts and special shipping fees, and
the complete methods `ship` and `cancel`. The tests from our Phase A designs reached all of them, so no
test had to be added only for coverage.

**Targeted tests:** we also looked for behaviour that is executed but not checked. In the 105-test suite
`coupon` and `express` always had the same value when they were passed through `place`. Swapping the two
arguments in a temporary copy was not detected, although coverage was 100 %. We added EP-8 (coupon only)
and EP-9 (express only), which detect the swap. The suite then had 107 tests.

**Remaining gaps:** no statement or branch is missed. The return value of `place` is executed but not
checked (see the mutation section). Inputs outside the scope of the brief are not tested.

## Mutation experiment

**Procedure.** The baseline is the corrected code with a passing suite. For every run a script exports the
commit into a new temporary folder, changes one line, runs pytest and records the result. So only one
mutant is active at a time and no mutant was ever committed. Each mutant was run against both suites.

| ID | File:line | Original → modified | Starter | Extended | Classification (extended) | Killed by |
|---|---|---|---|---|---|---|
| M1 | pricing.py:4 | `subtotal >= 10000` → `subtotal > 10000` | survived | 5 failed | killed | BV-D5, BV-D8, BV-T5, DC1, DC2 |
| M2 | pricing.py:16 | `subtotal >= 15000` → `subtotal > 15000` | survived | 9 failed | killed | BV-S4, BV-S7, BV-S9, BV-T8, BV-T9, SC1–SC4 |
| M3 | pricing.py:19 | `return 500` → `return 1000` | survived | 8 failed | killed | BV-S6, BV-T3–BV-T6, SC5, SC6, orders EP-6 |
| M4 | pricing.py:22 | `return 1000` → `return 1500` | **killed** | 20 failed | killed | starter `test_standard_shipping`, BV-S2, BV-S3 and 17 others |
| M5 | orders.py:14 | `quantity > stock` → `quantity >= stock` | survived | 3 failed | killed | BV-Q5, BV-K2, BV-K5 |
| M6 | orders.py:30 | `status != 'PLACED'` → `status == 'PLACED'` | survived | 7 failed | killed | ST-V3, ST-I5, ST-I7, ST-I8, ST-M1, ST-M3, EP-I0c |
| M7 | orders.py:12 | first `or` → `and` | survived | 4 failed | killed | EP-A0a, BV-Q2, EP-I1b, ST-M4 |
| M8 | orders.py:12 | second `or` → `and` | survived | 4 failed | killed | BV-Q2, BV-U2, EP-I1b, ST-M4 |

Mutation score = killed / (killed + non-equivalent survived) × 100. Equivalent: 0, invalid: 0, timeout: 0.

| Suite | Killed | Survived | Mutation score |
|---|---|---|---|
| Starter | 1 | 7 | 1/8 = **12.5 %** |
| Extended | 8 | 0 | 8/8 = **100 %** |

**Surviving mutants and additional tests.** No mutant of M1–M8 survived the extended suite. To look for
weaknesses that our own eight mutants do not show, we generated 71 single-change mutants
automatically (some are identical to M1–M8). 70 were killed and one survived: `return total` → `return None` in `place`
(orders.py:20). This mutant is **not equivalent**, because `place` returns a different value. We
deliberately did not add a test for it: the brief only requires that a successful order *stores* its total, which
is tested. A test of the return value would take the expected result from the implementation instead of the
specification. If the return value were specified, this assertion would kill the mutant:
`assert shop.place('O1', 'A', 1, 2000) == shop.orders['O1']['total']`.
The sweep is reported separately and is not part of the score above.

**Coverage and mutation score.** Coverage shows which code was executed; the mutation score shows whether
the tests notice a change in it. The starter suite executes the mutated line of six of the eight mutants
but kills only one of them.

## Continuous integration

The supplied workflow runs on every push and pull request. It uses one Ubuntu runner, installs Python 3.12 and
the packages from `requirements.txt`, runs the whole suite with statement and branch coverage, and uploads
`coverage.xml` as an artifact, even if tests fail (`if: always()`). It does not enforce a minimum coverage. We
did not change the workflow.

| Run | Code | Result | Tests |
|---|---|---|---|
| [50792213720](https://github.com/Alihanesentas/bookstore_project/actions/runs/50792213720) | corrected code (`cb38ce1`) | success | 107 passed |
| [51816689452](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816689452) | temporary fault (`c5247ad`) | **failure** | 2 failed, 105 passed |
| [51816751662](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816751662) | fault reverted (`6d176e4`) | success | 107 passed |

The temporary fault calculated shipping from the discounted subtotal, which violates R-P7. The log
shows two failed tests, BV-T8 and BV-T9, with totals that are 1,000 and 500 cents too high. The requirement ID in
the test names points directly to the broken rule. Coverage was 100 % in the red run as well.

## Conclusion

**Which tests were most effective?** The exact-boundary tests and the invalid state transitions. They found
all three defects: premium discount at 10,000 (D-P1), ordering exactly the available stock (D-O1) and
cancelling a SHIPPED order (D-O2). In the mutation experiment every one of
the eight mutants was killed by at least one boundary or state-transition test. Values in the middle of a
partition found none of the defects.

**Did high coverage guarantee fault detection?** No. We saw this in four cases with a suite that reaches
100 % statement and branch coverage: the original code with all three defects passed 96 tests when the nine failing tests were
left out; swapped `coupon` and `express` arguments were not detected by 105 tests; the mutant
`return None` still survives; and the red CI run also reported 100 %.

**How did CI support regression testing?** Every push ran the complete suite in a clean environment,
independent of our own machines. The temporary fault was reported without anyone starting the tests, and
the log was enough to locate it. CI only reports, however: the faulty commit was already on `main`.

**Which limitations remain?**

- The eight mutants were chosen by us, and the 71 generated ones use a fixed list of operators. Neither
  result proves that the code has no defects.
- Two points of the brief needed interpretation or are not specified: reusing the ID of a cancelled order (we
  expect `ValueError`) and the return value of `place` (not tested).
- Input types outside the brief, concurrent use and performance were not tested.
- CI uses one operating system and one Python version, and package versions are ranges, not fixed.

## Contribution statement [TEAM]

Based on the responsibilities in our plan and the commit history. Both members must confirm it.

| Work | Member |
|---|---|
| Baseline, pricing designs (EP/BVA, decision tables), 58 pricing tests, defect D-P1 and its fix | Alihan |
| Orders designs (EP/BVA, state transitions), 47 orders tests, defects D-O1 and D-O2 and their fixes | Beşir |
| Coverage before/after, mutants M1–M4 | Alihan |
| Coverage gaps and targeted tests, mutants M5–M8, combined mutation analysis and sweep | Beşir |
| Traceability table, workflow analysis, the three CI runs | Alihan |
| Flaky-test demonstration, repair and repeated runs | Beşir |
| Report | pricing part: Alihan; orders and flaky part: Beşir; joint sections: both |

**[TEAM]** If the course requires a statement about the use of AI tools, add it here.
