# Phase B – Targeted orders tests and remaining gaps

Recorded by Beşir (member B) on 16 Dec 2026. Continues `coverage_analysis.md` (member A), which
contains the before/after calculation.
Environment: Python 3.12.10, pytest 8.4.2, pytest-cov 7.1.0, Windows 11
(`evidence/phaseB_original/environment_besir.txt`).

## 1. Missed branches

None. The extended suite (105 tests) was measured again on this machine and gives the same counts
as member A's run: 50 / 50 statements and 26 / 26 branch outcomes, of which `orders.py` has
27 / 27 and 10 / 10. No test was therefore needed to raise the percentages.

We looked instead for behaviour that is executed but not really checked in `orders.py`.

## 2. Gap found: coupon and express were never tested separately through `place`

`place` passes its three flags to `order_total` (`orders.py`, line 16). Flag combinations used by
accepted orders in the 105-test suite:

| premium | coupon | express | Used by |
|---|---|---|---|
| False | False | False | most tests |
| True | False | False | EP-6 |
| False | True | True | EP-5 |

Coupon and express always had the same value. If `place` passed them in the wrong order, no
expected total would change. The pricing tests cannot notice this either, because they call the
pricing functions directly.

### Experiment

In a temporary copy of the project, line 16 was changed from
`order_total(quantity * unit_price, premium, coupon, express)` to
`order_total(quantity * unit_price, premium, express, coupon)`.

| Suite | Result with the swapped flags | File |
|---|---|---|
| Before (105 tests) | 105 passed, coverage 100 % – **fault not detected** | `swapped_flags_before_term.txt` |
| After (107 tests) | 105 passed, 2 failed (EP-8, EP-9) – **fault detected** | `swapped_flags_after_term.txt` |

### Targeted tests added

Both are in `test_place_representative_valid` (R-O7, "stores its calculated total"), with
quantity 3 and unit price 2,000, so the subtotal is 6,000.

| ID | coupon | express | Expected total (spec) | Total with swapped flags |
|---|---|---|---|---|
| EP-8 | True | False | 6,000 − 300 + 1,000 = 6,700 | 7,500 |
| EP-9 | False | True | 6,000 − 0 + 1,500 = 7,500 | 6,700 |

The supplied code passes the flags correctly, so this is a gap in our tests and not a defect.

## 3. Coverage after the targeted tests

`python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml`
(`after_targeted_term.txt`, `after_targeted_coverage.xml`)

| Suite | Tests | Statement coverage | Branch coverage |
|---|---|---|---|
| Extended | 105 passed | 50 / 50 = 100 % | 26 / 26 = 100 % |
| Extended + EP-8, EP-9 | 107 passed | 50 / 50 = 100 % | 26 / 26 = 100 % |

The percentages are the same, although the second suite detects a fault that the first one misses.

## 4. Remaining gaps in `orders.py`

1. **Compound condition, line 12**
   (`sku not in self.stock or quantity <= 0 or unit_price <= 0`). Branch coverage only needs one
   True and one False result. We recorded the inputs of every `place` call to see which
   sub-condition caused the rejection:

   | True sub-condition | Tests |
   |---|---|
   | only unknown SKU | EP-A0a (`test_unknown_sku_raises_value_error`) |
   | only quantity ≤ 0 | BV-Q1, BV-Q2, EP-1, EP-I1b, ST-M4 |
   | only unit price ≤ 0 | BV-U1, BV-U2, EP-3 |
   | quantity and unit price | BV-U4 |
   | none | all tests that pass this check |

   Each sub-condition decides the result alone at least once, so this is not an open gap. An
   unknown SKU combined with an invalid quantity or price is not tested; the spec requires
   `ValueError` in each case.

2. **Return value of `place`, line 20.** `return total` is executed and counts as covered, but no
   test checks it: after changing it to `return None` in the temporary copy, all 105 tests still
   passed. The spec only requires the total to be **stored**, which is checked. We did not add
   an assertion for behaviour that the spec does not require.

3. **Inputs outside the spec scope** (non-integer quantities, non-string IDs, negative initial
   stock) are not tested, because spec §4 excludes them.

4. Whether the assertions are strong enough to detect other small faults is measured by the
   mutation experiment (17–19 Dec). The swapped-flags change above is not one of those mutants.
