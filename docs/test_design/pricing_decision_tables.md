# Pricing – Decision Tables (discount and shipping)

Phase A design for `bookstore/pricing.py`. Author: Alihan (member A).
Oracle: section 4 "Authoritative functional requirements" of the project instructions, **not**
the supplied implementation. Requirement IDs (R-P1 … R-P7) are defined in
[`pricing_ep_bva.md`](pricing_ep_bva.md).

As required by the brief, discount and shipping get **separate** tables. Each uses one threshold
condition and two Boolean flags. Negative subtotals are handled separately (section 3), so every
rule in the tables below assumes `subtotal ≥ 0`.

Notation: `T` = true, `F` = false, `–` = don't care (the rule's action is the same for both
values of the condition).

## 1. Discount – `discount_rate(subtotal, premium, coupon)`

Conditions:

- **C1**: `subtotal ≥ 10,000` (premium threshold, R-P2)
- **C2**: `premium`
- **C3**: `coupon`

Action: discount rate in percent.

### 1.1 Complete table (2³ = 8 rules)

| Rule | C1 subtotal ≥ 10,000 | C2 premium | C3 coupon | Rate (%) | Req. |
|---|---|---|---|---|---|
| DC1 | T | T | T | 15 | R-P2, R-P3 (no stacking) |
| DC2 | T | T | F | 15 | R-P2 |
| DC3 | T | F | T | 5 | R-P3 |
| DC4 | T | F | F | 0 | R-P3 |
| DC5 | F | T | T | 10 | R-P2, R-P3 (no stacking) |
| DC6 | F | T | F | 10 | R-P2 |
| DC7 | F | F | T | 5 | R-P3 |
| DC8 | F | F | F | 0 | R-P3 |

### 1.2 Reduced table (4 rules)

| Rule | C1 subtotal ≥ 10,000 | C2 premium | C3 coupon | Rate (%) | Merges | Req. |
|---|---|---|---|---|---|---|
| DR1 | T | T | – | 15 | DC1, DC2 | R-P2, R-P3 |
| DR2 | F | T | – | 10 | DC5, DC6 | R-P2, R-P3 |
| DR3 | – | F | T | 5 | DC3, DC7 | R-P3 |
| DR4 | – | F | F | 0 | DC4, DC8 | R-P3 |

Check: DR1 + DR2 + DR3 + DR4 cover 2 + 2 + 2 + 2 = 8 rules, each complete rule exactly once,
and no two reduced rules overlap (DR1/DR2 need premium = T, DR3/DR4 need premium = F).

### 1.3 Justification of the don't-cares

- **C3 (coupon) is "–" when premium = T** (DR1, DR2): the spec says "Premium and coupon
  discounts do not stack". A premium customer gets 15% or 10% whether or not a coupon is used,
  so DC1 = DC2 and DC5 = DC6.
- **C1 (threshold) is "–" when premium = F** (DR3, DR4): the 10,000 threshold appears only in
  the premium sentence. For non-premium customers the rate depends only on the coupon
  (5% or 0%), so DC3 = DC7 and DC4 = DC8.
- **C1 and C2 cannot both be "–"**: the premium rate changes with the threshold (15 vs 10), and
  the premium/non-premium rates differ, so no further merge is possible without changing an
  action.

## 2. Shipping – `shipping_fee(subtotal, premium, express)`

Conditions:

- **C1**: `subtotal ≥ 15,000` (free-shipping threshold, R-P4)
- **C2**: `premium`
- **C3**: `express`

Action: shipping fee in cents.

### 2.1 Complete table (2³ = 8 rules)

| Rule | C1 subtotal ≥ 15,000 | C2 premium | C3 express | Fee (cents) | Req. |
|---|---|---|---|---|---|
| SC1 | T | T | T | 0 | R-P4 |
| SC2 | T | T | F | 0 | R-P4 |
| SC3 | T | F | T | 0 | R-P4 |
| SC4 | T | F | F | 0 | R-P4 |
| SC5 | F | T | T | 500 | R-P5 |
| SC6 | F | T | F | 500 | R-P5 |
| SC7 | F | F | T | 1,500 | R-P5 |
| SC8 | F | F | F | 1,000 | R-P5 |

### 2.2 Reduced table (4 rules)

| Rule | C1 subtotal ≥ 15,000 | C2 premium | C3 express | Fee (cents) | Merges | Req. |
|---|---|---|---|---|---|---|
| SR1 | T | – | – | 0 | SC1, SC2, SC3, SC4 | R-P4 |
| SR2 | F | T | – | 500 | SC5, SC6 | R-P5 |
| SR3 | F | F | T | 1,500 | SC7 | R-P5 |
| SR4 | F | F | F | 1,000 | SC8 | R-P5 |

Check: 4 + 2 + 1 + 1 = 8 complete rules, each covered exactly once, no overlap.

### 2.3 Justification of the don't-cares

- **C2 and C3 are "–" when C1 = T** (SR1): "Shipping is free for subtotals of at least 15,000
  cents" has no exception for any flag, so SC1–SC4 all give 0.
- **C3 (express) is "–" when C1 = F and premium = T** (SR2): the spec gives "premium shipping
  costs 500 cents" without mentioning express, and the 1,500 express fee is explicitly for
  **non-premium** customers. So SC5 = SC6 = 500.
- **SR3 and SR4 cannot be merged**: non-premium express (1,500) and other shipping (1,000) have
  different actions.

## 3. Negative subtotal (handled separately)

| Rule | Condition | premium | coupon / express | Action | Req. |
|---|---|---|---|---|---|
| DN | `subtotal < 0` in `discount_rate` | – | – | `ValueError` | R-P1 |
| SN | `subtotal < 0` in `shipping_fee` | – | – | `ValueError` | R-P1 |
| TN | `subtotal < 0` in `order_total` | – | – | `ValueError` | R-P1 |

All flags are don't-care: R-P1 says negative subtotals "must raise ValueError" with no
exception, so the error must win over every flag combination. This is why the threshold
conditions above are only defined for `subtotal ≥ 0`. Tests check DN and SN with all four
flag combinations (to confirm the don't-cares) and TN with a representative combination.

## 4. Turning rules into tests (13 Dec)

The threshold conditions are realised with the BVA boundary values from `pricing_ep_bva.md`,
so each rule also exercises the edge of its condition:

| Condition | Value used for T | Value used for F |
|---|---|---|
| Discount C1 (`≥ 10,000`) | 10,000 | 9,999 |
| Shipping C1 (`≥ 15,000`) | 15,000 | 14,999 |
| Negative subtotal | −1 | – |

- Every **complete** rule (DC1–DC8, SC1–SC8) gets one test. Testing all eight complete rules,
  instead of only the four reduced ones, also checks that the don't-cares really hold in the
  implementation (e.g. that a coupon never changes a premium rate).
- The **reduced** rules are covered because each reduced rule is the union of the complete
  rules listed in its "Merges" column; the test ids record both (e.g. `DC2/DR1`).
- DN and SN are tested with all four flag combinations.

Expected Phase B observation (hypothesis only, from reading the code): rules DC1 and DC2 use
subtotal = 10,000, where the implementation appears to use `> 10000` instead of `>= 10000`.
These tests are expected to fail on the original code; the actual result will be recorded in
`evidence/phaseB_original/`.
