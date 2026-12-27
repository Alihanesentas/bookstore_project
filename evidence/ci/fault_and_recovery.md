# Phase C – Temporary fault and recovery (CI runs 2 and 3 of 3)

Recorded by Alihan (member A) on 25 Dec 2026 (catch-up for the 22 Dec task).
Run 1 (success on the corrected code) is recorded in `successful_run.md`.

## The three runs

| | Run 1 – success | Run 2 – temporary fault | Run 3 – restored |
|---|---|---|---|
| Run | [50792213720](https://github.com/Alihanesentas/bookstore_project/actions/runs/50792213720) | [51816689452](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816689452) | [51816751662](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816751662) |
| Commit | `cb38ce1` | `c5247ad` | `6d176e4` (`git revert` of `c5247ad`) |
| Created (UTC) | 2026-12-21 11:37:55 | 2026-12-25 16:45:24 | 2026-12-25 16:45:54 |
| Conclusion | **success** | **failure** | **success** |
| Tests | 107 passed | **2 failed, 105 passed** | 107 passed |
| Coverage (`TOTAL`) | 50 0 26 0 100% | 50 0 26 0 **100%** | 50 0 26 0 100% |
| Python | 3.12.16 | 3.12.16 | 3.12.16 |
| Artifact `coverage` | 17433113176 | 17860752451 (720 bytes) | 17859938036 (719 bytes) |

## The fault

One argument in `order_total` (`bookstore/pricing.py`, line 27): the shipping fee is computed from
the discounted subtotal instead of the original one.

```diff
-    return subtotal - discount + shipping_fee(subtotal, premium, express)
+    return subtotal - discount + shipping_fee(subtotal - discount, premium, express)
```

It violates **R-P7** ("Shipping eligibility is based on the original subtotal"). We chose it because
it is a plausible refactoring mistake and is not one of the mutants M1–M8. It changes the
result only when the subtotal is at least 15,000 but the discounted subtotal is below 15,000.

## What the log of run 2 shows

File: `run_fault/run_51816689452.log`.

| Log line | Content |
|---|---|
| 108 | checked-out commit `c5247ad…` |
| 247, 248 | `BV-T8_R-P4_R-P7` and `BV-T9_R-P4_R-P7` `FAILED` |
| 307–308 | `assert 15250 == 14250`, `order_total(15000, False, True, False)` |
| 332–333 | `assert 13250 == 12750`, `order_total(15000, True, False, False)` |
| 352 | `2 failed, 105 passed in 0.17s` |
| 353 | `Process completed with exit code 1` → step and job fail |
| 382 | artifact uploaded although the tests failed (`if: always()`) |

**Diagnosis from the log alone.** The totals are too high by exactly 1,000 (standard shipping) and
500 (premium shipping). So free shipping was not applied at subtotal 15,000. All `shipping_fee` tests
at 15,000 pass, so the fee function is correct and the wrong value must be passed by `order_total`.
The requirement ID in the test names (R-P7) states the broken rule directly.

The same two tests failed locally before the push (`run_fault/local_pytest_v.txt`).

## Recovery

`git revert` created commit `6d176e4`. `git diff b730431 6d176e4 -- bookstore tests` is empty, so the
application and the tests are identical to the state before the fault. Run 3 is green with 107 passed.
The faulty commit stays in the history on purpose, as evidence.

## Observations

- **Coverage did not notice the fault.** Run 2 has 100 % statement and 100 % branch coverage, the
  same as the green runs. Only the assertions of two tests detected it.
- **Two of 107 tests detect this fault.** Both are the EP-R3 cases of the design (original subtotal
  ≥ 15,000, discounted subtotal < 15,000). No orders test and no `shipping_fee` test can see it.
- **CI reports, it does not block.** The faulty commit was already on `main` when the run became red.
  Preventing that would need a pull request with a required status check.

## Files

- `run_fault/`, `run_restored/`: full log (`gh run view <id> --log`), summary
  (`gh run view <id>`) and screenshot (taken on 27 Dec) of each run.
- `run_fault/local_pytest_v.txt`: local run of the faulty code before the push.
