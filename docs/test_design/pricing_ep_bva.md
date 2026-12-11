# Pricing – Equivalence Partitioning and Boundary Value Analysis

Phase A design for `bookstore/pricing.py` (`discount_rate`, `shipping_fee`, `order_total`).
Author: Alihan (member A). Oracle: section 4 "Authoritative functional requirements" of the
project instructions, **not** the supplied implementation. All expected values below were
derived from the requirements text.

## 1. Requirements under test

| ID | Requirement (from spec §4, Pricing) |
|---|---|
| R-P1 | A negative subtotal raises `ValueError`. Zero is a valid subtotal. |
| R-P2 | Premium customers get 15% discount when subtotal ≥ 10,000 cents, otherwise 10%. |
| R-P3 | Non-premium customers get 5% with a coupon, otherwise 0%. Premium and coupon do not stack. |
| R-P4 | Shipping is free when subtotal ≥ 15,000 cents. |
| R-P5 | Below 15,000: premium shipping 500; non-premium express 1,500; other 1,000. |
| R-P6 | Total = subtotal − discount + shipping; discount amount rounded down to whole cents. |
| R-P7 | Shipping eligibility is based on the original subtotal (not the discounted one). |

## 2. Input domain

| Input | Type (spec scope) | Domain |
|---|---|---|
| `subtotal` | integer cents | all integers (no upper bound stated) |
| `premium`, `coupon`, `express` | Boolean | {True, False} |

Non-integer or non-Boolean inputs are outside the required scope (spec §4) and are not tested.

The subtotal has two thresholds (10,000 for discount, 15,000 for shipping) and one validity
limit (0). Combinations of the Boolean flags are covered by the decision tables (separate
design, 12 Dec); here the flags are fixed to the values that make each threshold observable.

## 3. Equivalence partitions

### 3.1 Subtotal – per function

| Partition | Range | Valid? | `discount_rate` (premium) | `discount_rate` (non-premium) | `shipping_fee` | Req. |
|---|---|---|---|---|---|---|
| EP-S0 | subtotal < 0 | invalid | `ValueError` | `ValueError` | `ValueError` | R-P1 |
| EP-S1 | 0 ≤ subtotal ≤ 9,999 | valid | 10 | 5 / 0 | 500 / 1,500 / 1,000 | R-P2, R-P3, R-P5 |
| EP-S2 | 10,000 ≤ subtotal ≤ 14,999 | valid | 15 | 5 / 0 | 500 / 1,500 / 1,000 | R-P2, R-P3, R-P5 |
| EP-S3 | subtotal ≥ 15,000 | valid | 15 | 5 / 0 | 0 | R-P2, R-P3, R-P4 |

The discount function on its own only distinguishes {<0, 0–9,999, ≥10,000}, and the shipping
function only {<0, 0–14,999, ≥15,000}. Intersecting the two gives the four partitions above,
which are the partitions relevant for `order_total`.

Zero is listed explicitly by the spec as valid, so it is treated as a value that must be tested
on its own (it is also the lower boundary of EP-S1).

Representative (mid-partition) values: EP-S0 = −5,000; EP-S1 = 5,000; EP-S2 = 12,000;
EP-S3 = 20,000.

### 3.2 Boolean flags

| Partition | Values | Notes |
|---|---|---|
| EP-P | premium ∈ {True, False} | premium True decides discount (R-P2) and shipping (R-P5) |
| EP-C | coupon ∈ {True, False} | only observable when premium = False (R-P3, no stacking) |
| EP-E | express ∈ {True, False} | only observable when premium = False and subtotal < 15,000 |

### 3.3 Output partitions of `order_total` (R-P6, R-P7)

| Partition | Description | Example |
|---|---|---|
| EP-R0 | discount amount is a whole number of cents | 10,000 premium → 1,500.00 → 1,500 |
| EP-R1 | discount amount has a fractional part → rounded down | 9,999 premium → 999.9 → 999 |
| EP-R2 | discount is non-zero but < 1 cent → 0 | 19 coupon → 0.95 → 0 |
| EP-R3 | original subtotal ≥ 15,000 but discounted subtotal < 15,000 → still free shipping | 15,000 coupon → 14,250, shipping 0 |

EP-R3 is the only partition that separates "shipping on original subtotal" from "shipping on
discounted subtotal", so it is the key test for R-P7.

## 4. Boundary value analysis

Subtotal is an integer, so each boundary is tested with three values: just below, on, and just
above (3-value BVA). Boundaries: **0** (invalid/valid), **10,000** (premium discount) and
**15,000** (free shipping).

### 4.1 `discount_rate(subtotal, premium, coupon)`

| ID | subtotal | premium | coupon | Expected | Req. | Why |
|---|---|---|---|---|---|---|
| BV-D1 | −1 | False | False | `ValueError` | R-P1 | last invalid value |
| BV-D2 | 0 | False | False | 0 | R-P1, R-P3 | first valid value |
| BV-D3 | 1 | True | False | 10 | R-P2 | just above 0 |
| BV-D4 | 9,999 | True | False | 10 | R-P2 | just below premium threshold |
| BV-D5 | 10,000 | True | False | **15** | R-P2 | on threshold ("at least") |
| BV-D6 | 10,001 | True | False | 15 | R-P2 | just above threshold |
| BV-D7 | 10,000 | False | True | 5 | R-P3 | threshold must not affect coupon rate |
| BV-D8 | 10,000 | True | True | 15 | R-P3 | no stacking at the threshold |

### 4.2 `shipping_fee(subtotal, premium, express)`

| ID | subtotal | premium | express | Expected | Req. | Why |
|---|---|---|---|---|---|---|
| BV-S1 | −1 | False | False | `ValueError` | R-P1 | last invalid value |
| BV-S2 | 0 | False | False | 1,000 | R-P1, R-P5 | zero is valid, below free threshold |
| BV-S3 | 14,999 | False | False | 1,000 | R-P5 | just below free threshold |
| BV-S4 | 15,000 | False | False | **0** | R-P4 | on threshold ("at least") |
| BV-S5 | 15,001 | False | False | 0 | R-P4 | just above threshold |
| BV-S6 | 14,999 | True | False | 500 | R-P5 | premium just below threshold |
| BV-S7 | 15,000 | True | False | 0 | R-P4 | free overrides premium fee |
| BV-S8 | 14,999 | False | True | 1,500 | R-P5 | express just below threshold |
| BV-S9 | 15,000 | False | True | 0 | R-P4 | free overrides express fee |

### 4.3 `order_total(subtotal, premium, coupon, express)`

Expected total = subtotal − ⌊subtotal × rate / 100⌋ + shipping(original subtotal).

| ID | subtotal | premium | coupon | express | Discount | Shipping | Expected total | Req. |
|---|---|---|---|---|---|---|---|---|
| BV-T1 | −1 | False | False | False | – | – | `ValueError` | R-P1 |
| BV-T2 | 0 | False | False | False | 0 | 1,000 | 1,000 | R-P1, R-P6 |
| BV-T3 | 0 | True | False | False | 0 | 500 | 500 | R-P1, R-P6 |
| BV-T4 | 9,999 | True | False | False | 999 (999.9) | 500 | 9,500 | R-P6 (EP-R1) |
| BV-T5 | 10,000 | True | False | False | 1,500 | 500 | **9,000** | R-P2, R-P6 |
| BV-T6 | 10,001 | True | False | False | 1,500 (1,500.15) | 500 | 9,001 | R-P6 (EP-R1) |
| BV-T7 | 14,999 | False | True | True | 749 (749.95) | 1,500 | 15,750 | R-P5, R-P6 |
| BV-T8 | 15,000 | False | True | False | 750 | 0 | 14,250 | R-P4, R-P7 (EP-R3) |
| BV-T9 | 15,000 | True | False | False | 2,250 | 0 | 12,750 | R-P4, R-P7 (EP-R3) |
| BV-T10 | 19 | False | True | False | 0 (0.95) | 1,000 | 1,019 | R-P6 (EP-R2) |

BV-T8/BV-T9: if shipping were computed on the discounted subtotal (14,250 / 12,750), a fee
would be added (1,000 / 500). The expected totals above follow R-P7.

### 4.4 Representative (non-boundary) values

| ID | Call | Expected | Partition |
|---|---|---|---|
| EP-1 | `discount_rate(-5000, True, True)` | `ValueError` | EP-S0 |
| EP-2 | `shipping_fee(-5000, True, True)` | `ValueError` | EP-S0 |
| EP-3 | `discount_rate(5000, True, False)` | 10 | EP-S1 |
| EP-4 | `discount_rate(12000, True, False)` | 15 | EP-S2 |
| EP-5 | `shipping_fee(12000, False, False)` | 1,000 | EP-S2 |
| EP-6 | `shipping_fee(20000, True, True)` | 0 | EP-S3 |
| EP-7 | `order_total(20000, False, False, False)` | 20,000 | EP-S3 |

## 5. Notes for implementation (13 Dec) and Phase B

- Every row above becomes one parametrized pytest case; the row ID and requirement ID go in
  the test id / docstring for traceability.
- `ValueError` rows use `pytest.raises(ValueError)`.
- The bold rows (BV-D5, BV-T5) sit exactly on the premium threshold. Reading the code
  suggests the implementation uses `> 10000` instead of `>= 10000`, so these tests are
  expected to fail on the original code. This is a hypothesis only; the actual outcome will be
  recorded in `evidence/phaseB_original/` on 14 Dec before any fix.
- The starter suite only covers one EP-S1 shipping case (`shipping_fee(5000, False, False)`),
  so none of the thresholds or the invalid partition are tested at baseline.
