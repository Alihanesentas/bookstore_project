# Report draft – Pricing (member A)

Written by Alihan on 25 Dec 2026 (catch-up for the 23 Dec task). This is the pricing part of the
final report; it will be merged with the orders part (member B) and the joint sections. All results
come from the files named in "Evidence" at the end.

## 1. Pricing: test design

### 1.1 Scope and oracle

The pricing module has three pure functions: `discount_rate`, `shipping_fee` and `order_total`. The
only oracle was section 4 of the project brief. All expected values were calculated from that text
before the tests were run. Inputs are integer cents and Boolean flags; other types are out of scope.

| ID | Requirement |
|---|---|
| R-P1 | A negative subtotal raises `ValueError`. Zero is valid. |
| R-P2 | Premium customers get 15 % discount for subtotals of at least 10,000, otherwise 10 %. |
| R-P3 | Non-premium customers get 5 % with a coupon, otherwise 0 %. Premium and coupon do not stack. |
| R-P4 | Shipping is free for subtotals of at least 15,000. |
| R-P5 | Below 15,000: premium 500, non-premium express 1,500, other 1,000. |
| R-P6 | Total = subtotal − discount + shipping. The discount amount is rounded down to whole cents. |
| R-P7 | Shipping eligibility is based on the original subtotal. |

### 1.2 Equivalence partitioning

The discount function separates subtotals at 0 and 10,000, the shipping function at 0 and 15,000.
Combining both gives four partitions for the subtotal:

| Partition | Subtotal | Valid | Premium rate | Non-premium rate (coupon / none) | Shipping (premium / express / other) | Representative |
|---|---|---|---|---|---|---|
| EP-S0 | < 0 | no | `ValueError` | `ValueError` | `ValueError` | −5,000 |
| EP-S1 | 0 … 9,999 | yes | 10 % | 5 % / 0 % | 500 / 1,500 / 1,000 | 5,000 |
| EP-S2 | 10,000 … 14,999 | yes | 15 % | 5 % / 0 % | 500 / 1,500 / 1,000 | 12,000 |
| EP-S3 | ≥ 15,000 | yes | 15 % | 5 % / 0 % | 0 | 20,000 |

Each Boolean flag has two partitions. Their combinations are covered by the decision tables.

We also partitioned the **output** of `order_total`, because rounding and R-P7 cannot be seen in
the input partitions:

| Partition | Meaning | Test value |
|---|---|---|
| EP-R0 | discount is a whole number of cents | 10,000 premium → 1,500 |
| EP-R1 | discount has a fraction and is rounded down | 9,999 premium → 999.9 → 999 |
| EP-R2 | discount is below one cent | 19 with coupon → 0.95 → 0 |
| EP-R3 | original subtotal ≥ 15,000, discounted subtotal < 15,000 | 15,000 with coupon → 14,250, shipping 0 |

### 1.3 Boundary value analysis

The subtotal is an integer, so we used three-value BVA at the boundaries 0, 10,000 and 15,000.

| Boundary | Below | On | Above |
|---|---|---|---|
| 0 (validity) | −1 → `ValueError` (BV-D1, BV-S1, BV-T1) | 0 → rate 0 %, shipping 1,000 (BV-D2, BV-S2) | 1, premium → 10 % (BV-D3) |
| 10,000 (premium rate) | 9,999 → 10 % (BV-D4) | **10,000 → 15 % (BV-D5)** | 10,001 → 15 % (BV-D6) |
| 15,000 (free shipping) | 14,999 → 1,000 (BV-S3) | 15,000 → 0 (BV-S4) | 15,001 → 0 (BV-S5) |

Further boundary tests repeat the thresholds with other flags (BV-D7, BV-D8, BV-S6 to BV-S9).
The order total is tested at the same points:

| ID | Subtotal | Flags | Discount | Shipping | Expected total |
|---|---|---|---|---|---|
| BV-T1 | −1 | none | – | – | `ValueError` |
| BV-T2 | 0 | none | 0 | 1,000 | 1,000 |
| BV-T3 | 0 | premium | 0 | 500 | 500 |
| BV-T4 | 9,999 | premium | 999 | 500 | 9,500 |
| BV-T5 | 10,000 | premium | 1,500 | 500 | **9,000** |
| BV-T6 | 10,001 | premium | 1,500 | 500 | 9,001 |
| BV-T7 | 14,999 | coupon, express | 749 | 1,500 | 15,750 |
| BV-T8 | 15,000 | coupon | 750 | 0 | 14,250 |
| BV-T9 | 15,000 | premium | 2,250 | 0 | 12,750 |
| BV-T10 | 19 | coupon | 0 | 1,000 | 1,019 |

BV-T8 and BV-T9 are the only tests that can distinguish R-P7 from the wrong rule "shipping on the
discounted subtotal".

### 1.4 Decision tables

Discount and shipping have separate tables, each with one threshold condition and two flags.
Negative subtotals are handled separately: they raise `ValueError` for every flag combination
(rules DN, SN and TN). T = true, F = false, – = don't care.

**Discount, complete table**

| | DC1 | DC2 | DC3 | DC4 | DC5 | DC6 | DC7 | DC8 |
|---|---|---|---|---|---|---|---|---|
| Subtotal ≥ 10,000 | T | T | T | T | F | F | F | F |
| Premium | T | T | F | F | T | T | F | F |
| Coupon | T | F | T | F | T | F | T | F |
| **Rate (%)** | 15 | 15 | 5 | 0 | 10 | 10 | 5 | 0 |

**Discount, reduced table**

| | DR1 | DR2 | DR3 | DR4 |
|---|---|---|---|---|
| Subtotal ≥ 10,000 | T | F | – | – |
| Premium | T | T | F | F |
| Coupon | – | – | T | F |
| **Rate (%)** | 15 | 10 | 5 | 0 |
| Merged rules | DC1, DC2 | DC5, DC6 | DC3, DC7 | DC4, DC8 |

- *Coupon is don't care for premium customers*, because premium and coupon discounts do not stack.
- *The threshold is don't care for non-premium customers*, because it appears only in the premium rule.
- No further merge is possible: the four remaining rules have four different actions.

**Shipping, complete table**

| | SC1 | SC2 | SC3 | SC4 | SC5 | SC6 | SC7 | SC8 |
|---|---|---|---|---|---|---|---|---|
| Subtotal ≥ 15,000 | T | T | T | T | F | F | F | F |
| Premium | T | T | F | F | T | T | F | F |
| Express | T | F | T | F | T | F | T | F |
| **Fee (cents)** | 0 | 0 | 0 | 0 | 500 | 500 | 1,500 | 1,000 |

**Shipping, reduced table**

| | SR1 | SR2 | SR3 | SR4 |
|---|---|---|---|---|
| Subtotal ≥ 15,000 | T | F | F | F |
| Premium | – | T | F | F |
| Express | – | – | T | F |
| **Fee (cents)** | 0 | 500 | 1,500 | 1,000 |
| Merged rules | SC1–SC4 | SC5, SC6 | SC7 | SC8 |

- *Both flags are don't care from 15,000 upwards*, because free shipping has no exception.
- *Express is don't care for premium customers below 15,000*, because the express fee applies only to
  non-premium customers.

In both reductions, every complete rule belongs to exactly one reduced rule. We still test all
eight complete rules of each table. A test of the reduced rules alone would assume that the
don't-cares hold in the code instead of checking it.

### 1.5 Test implementation

`tests/test_pricing.py` contains 58 tests. Each design row is one test case, and its ID names the
row and the requirement, for example `BV-D5_R-P2` or `DC2/DR1_R-P2`. Exceptions are checked with
`pytest.raises(ValueError)`. The functions have no state, so no fixtures are needed and the
tests are independent of each other.

| Group | Tests |
|---|---|
| BVA `discount_rate` (BV-D1 to BV-D8) | 8 |
| BVA `shipping_fee` (BV-S1 to BV-S9) | 9 |
| BVA `order_total` (BV-T1 to BV-T10) | 10 |
| Representative partition values (EP-1 to EP-7) | 7 |
| Discount decision table (DC1 to DC8) and negative subtotals (DN, 4 flag pairs) | 12 |
| Shipping decision table (SC1 to SC8) and negative subtotals (SN, 4 flag pairs) | 12 |
| **Total** | **58** |

## 2. Pricing: defect D-P1

On the original code (`208ca76`), 53 of the 58 pricing tests passed and 5 failed. All five
failures have the same input: a premium customer with a subtotal of exactly 10,000.

| Failing test | Call | Expected | Actual |
|---|---|---|---|
| BV-D5 | `discount_rate(10000, True, False)` | 15 | 10 |
| BV-D8 | `discount_rate(10000, True, True)` | 15 | 10 |
| BV-T5 | `order_total(10000, True, False, False)` | 9,000 | 9,500 |
| DC1 | `discount_rate(10000, True, True)` | 15 | 10 |
| DC2 | `discount_rate(10000, True, False)` | 15 | 10 |

| Field | Defect D-P1 |
|---|---|
| Summary | A premium customer with a subtotal of exactly 10,000 gets 10 % instead of 15 %. |
| Requirement | R-P2 ("at least 10,000 cents"); R-P6 is affected through the total |
| Location | `bookstore/pricing.py`, line 4 |
| Impact | The customer pays 500 cents too much. No error is raised, only a wrong amount. |
| Cause | Wrong relational operator: `subtotal > 10000` excludes the threshold value. |
| Correction | `subtotal >= 10000`, in its own commit `4ade4e3` |
| Result | All 58 pricing tests pass after the fix. No test was changed. |

The neighbouring values 9,999 and 10,001 gave correct results on the original code, so only a test on the
boundary itself can find this defect. The starter suite did not find it: its only direct pricing
test calls `shipping_fee(5000, False, False)`. We found no defect in the other pricing rules.

The defect also shows a limit of coverage. We ran the original code with the extended suite, but
without the nine tests that had failed on it (five for pricing, four for orders). Statement and
branch coverage were both 100 % and all 96 remaining tests passed, although all three defects of the
application were still present.

## Evidence

| Topic | File |
|---|---|
| Full test designs | `docs/test_design/pricing_ep_bva.md`, `docs/test_design/pricing_decision_tables.md` |
| Test-to-requirement mapping | `docs/traceability/traceability.md` |
| Failures on the original code | `evidence/phaseB_original/pricing_failures.md`, `pricing_pytest_v.txt` |
| Defect report and result after the fix | `docs/defects/pricing_defects.md`, `evidence/phaseB_fixes/pricing_fixes.md` |
| Coverage experiment | `evidence/coverage/coverage_analysis.md`, "Remaining gaps", item 2 |
