# Cross-reading by member A (Alihan) of member B's work

Date: 21 Dec 2026. Purpose: the brief requires that "all members must understand the tests and
results". Member A read member B's orders design, tests and the joint mutation analysis, and
re-checked the expected values against the specification (section 4 of the brief) by hand,
without looking at `orders.py` for the oracle.

Read: `docs/test_design/orders_ep_bva.md`, `docs/test_design/orders_state_transitions.md`,
`tests/test_orders.py` (47 tests), `docs/defects/orders_defects.md`,
`evidence/coverage/orders_gap_analysis.md`, `evidence/mutation/mutation_score.md` (19 Dec).

## 1. How the orders tests work (in A's words)

- **Fresh object per test.** The `shop` fixture builds a new `Bookstore({'A': 5})` for every
  test; tests that need other stock create their own object. No state is shared, so the tests
  can run in any order.
- **"Must not change" is checked, not assumed.** `assert_rejected` takes a deep copy of `stock`
  and `orders`, expects the exception with `pytest.raises`, and compares both dictionaries
  afterwards. This is how R-O6 and R-O11 ("must not change inventory or orders") are tested for
  every invalid case, not only the status.
- **Valid orders** are checked with `assert_placed`: stock reduced, total stored and status
  PLACED, which are exactly the three parts of R-O7.
- **Design → test mapping.** BV-Q/U/K are the boundaries of quantity, unit price and stock;
  EP-1…EP-9 are representative values (EP-4…EP-9 also check that `place` passes the
  premium/coupon/express flags to pricing correctly); ST-V/ST-I/ST-M are the cells of the
  state-transition table (3 valid + 9 invalid cells, plus 4 multi-order cases).
- **Exact boundaries that found the defects:** BV-Q5 (quantity = stock), BV-K2 (stock 1,
  quantity 1) and BV-K5 (second order takes exactly the rest) found D-O1; ST-I5
  (cancel a SHIPPED order) found D-O2.

## 2. Expected values re-calculated by A from the spec

| Test | Input | Calculation (spec §4) | Expected in test | OK |
|---|---|---|---|---|
| BV-Q5 | 5 × 2,000, no flags | 10,000 − 0 + 1,000 | 11,000 | ✓ |
| BV-U3 | 1 × 1, no flags | 1 − 0 + 1,000 | 1,001 | ✓ |
| BV-K5 | 2nd order 2 × 2,000 | 4,000 − 0 + 1,000 | 5,000 | ✓ |
| EP-5 | 3 × 2,000, coupon, express | 6,000 − 300 + 1,500 | 7,200 | ✓ |
| EP-6 | 2 × 6,000, premium | 12,000 − 1,800 (15 %) + 500 | 10,700 | ✓ |
| EP-7 | 4 × 5,000, no flags | 20,000 − 0 + 0 (≥ 15,000) | 20,000 | ✓ |
| EP-8 | 3 × 2,000, coupon only | 6,000 − 300 + 1,000 | 6,700 | ✓ |
| EP-9 | 3 × 2,000, express only | 6,000 − 0 + 1,500 | 7,500 | ✓ |
| ST-M1 | place 3, place 1, cancel first | 5 − 3 − 1 + 3 | stock 4 | ✓ |
| ST-I8 | place 2, cancel, cancel again | 5 − 2 + 2 (once only) | stock 5, not 7 | ✓ |

All values agree with A's own calculation from the spec.

## 3. Observations

1. **Tagging of R-O8 is not uniform (no effect on results).** ST-I5 and ST-I7 name R-O8 in
   their ids, but ST-I4 (ship a SHIPPED order) and ST-I8 (cancel a CANCELLED order) do not,
   although they test the same rule ("only PLACED orders can be shipped or cancelled"). The
   traceability table (`docs/traceability/traceability.md`) therefore lists 4 tests for R-O8
   and not 6. The tests themselves are correct, so they were not changed; this is noted only so that
   the report does not read the count as "R-O8 is tested less".
2. **R-O2 (existing SKU) has 2 tests**, the fewest of all requirements. This is enough for the
   two partitions EP-A0 (unknown) / EP-A1 (existing) of the design, and the SKU check is a single
   `in` test without a boundary.
3. **Return value of `place`.** No test checks what `place` returns (see section 4).

## 4. Review of the joint mutation analysis (`evidence/mutation/mutation_score.md`)

Member B wrote this analysis alone on 19 Dec. A checked it on 21 Dec:

- **Numbers.** M1–M4 outcomes and failing-test counts (5, 9, 8, 20) are the same as in A's own
  run of 18 Dec (`pricing_mutants_results.md`). Scores 1/8 = 12.5 % and 8/8 = 100 % are
  correct by the formula in the brief.
- **Section 5, claim 1.** A checked which mutated lines the starter suite reaches:
  `shipping_fee(5000, False, False)` and one non-premium order never reach `return 500`
  (pricing.py:19) or `cancel` (orders.py:30). The statement is correct.
- **Section 5, claim 2.** 60.0 % / 12.5 % = 4.8, so "almost five times" is correct.
- **Survivor `return total` → `return None`.** A agrees that it is **non-equivalent** and that
  it must stay in the report as a survivor. A also agrees with not adding a test: the spec only says
  that a successful order *stores* its total (R-O7), so a test on the return value would take
  the oracle from the implementation. Because the brief asks for "additional tests for surviving
  non-equivalent mutants", the report must state this reason explicitly and give the one-line
  test that would kill the mutant if the return value were specified.

Conclusion: A understands the orders tests and the mutation analysis, can explain them, and
found no error in the expected values or in the reported numbers.
