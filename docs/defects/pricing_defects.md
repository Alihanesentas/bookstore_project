# Pricing – Defect report

Author: Alihan (member A). Phase B, 15 Dec 2026.
Source of the failures: `evidence/phaseB_original/pricing_failures.md` (original code, commit
`208ca76`, recorded on 14 Dec before any fix). Requirement IDs are defined in
`docs/test_design/pricing_ep_bva.md` (R-P1 … R-P7); decision-table IDs (DC/DR) in
`docs/test_design/pricing_decision_tables.md`.

The defect is corrected in its own commit. Results after the fix are recorded in
`evidence/phaseB_fixes/`.

## D-P1 – Premium customer with subtotal exactly 10,000 gets 10% instead of 15%

| Field | Value |
|---|---|
| Requirement | R-P2: "Premium customers get 15% discount when subtotal ≥ 10,000 cents, otherwise 10%." The spec wording is "at least 10,000 cents". R-P6 (total = subtotal − discount + shipping) is affected through `order_total`. |
| Location | `bookstore/pricing.py`, `discount_rate`, line 4 |
| Severity | Major. Every premium order of exactly 10,000 cents is overcharged by 5% of the subtotal (500 cents). The error is silent: no exception, only a wrong amount. |
| Reproducing tests | `tests/test_pricing.py::test_discount_rate_boundaries[BV-D5_R-P2]`<br>`tests/test_pricing.py::test_discount_rate_boundaries[BV-D8_R-P3]`<br>`tests/test_pricing.py::test_order_total_boundaries[BV-T5_R-P2_R-P6]`<br>`tests/test_pricing.py::test_discount_decision_table[DC1/DR1_R-P2_R-P3]`<br>`tests/test_pricing.py::test_discount_decision_table[DC2/DR1_R-P2]` |
| Steps (BV-D5) | `from bookstore.pricing import discount_rate`<br>`discount_rate(10000, True, False)` |
| Expected | `15` |
| Actual | `10` |
| Steps (BV-T5) | `from bookstore.pricing import order_total`<br>`order_total(10000, True, False, False)` |
| Expected | `9000` (10,000 − 1,500 discount + 500 premium shipping) |
| Actual | `9500` (10,000 − 1,000 discount + 500 shipping) |
| Neighbouring values | 9,999 correctly gives 10% (BV-D4); 10,001 correctly gives 15% (BV-D6, BV-T6 → 9,001). Only the threshold value itself is wrong. With a coupon (BV-D8, DC1) the result is the same as without, so the "no stacking" rule of R-P3 is not violated; those tests fail only because of the threshold. |
| Not affected | `shipping_fee` (R-P4, R-P5), negative-subtotal checks (R-P1), rounding (R-P6) and shipping on the original subtotal (R-P7): all their tests pass on the original code. |
| Cause | Off-by-one relational operator: `if premium and subtotal > 10000:` excludes the value 10,000, while the requirement includes it. |
| Proposed correction | `if premium and subtotal >= 10000:` |
| Fix commit | "Fix D-P1: give premium 15% discount from subtotal 10000 inclusive" |
| Detected by starter suite? | No. The only starter pricing test is `shipping_fee(5000, False, False)`; `discount_rate` is never called at the threshold. |

## Not changed

- No test, requirement or assertion was changed to make a test pass.
- The baseline commit `208ca76` is unchanged; the original code can be checked out with
  `git checkout 208ca76 -- bookstore` (and restored with `git checkout main -- bookstore`).
- The orders defects (D-O1, D-O2) are reported and fixed separately by member B
  (`docs/defects/orders_defects.md`).
