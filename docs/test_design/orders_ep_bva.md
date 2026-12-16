# Orders – Equivalence Partitioning and Boundary Value Analysis

Phase A design for `bookstore/orders.py` (`Bookstore.place`).
Author: Beşir (member B). Oracle: section 4 "Authoritative functional requirements" of the
project instructions, **not** the supplied implementation. All expected values below were
derived from the requirements text.

`ship` and `cancel` (including unknown order IDs → `KeyError`) depend on the order status, not
on input ranges. They are covered by the state-transition table (separate design, 12 Dec).

## 1. Requirements under test

| ID | Requirement (from spec §4, Inventory and order lifecycle) |
|---|---|
| R-O1 | A new order requires a unique order ID. A duplicate raises `ValueError`. |
| R-O2 | A new order requires an existing SKU. An unknown SKU raises `ValueError`. |
| R-O3 | A new order requires a positive quantity, otherwise `ValueError`. |
| R-O4 | A new order requires a positive unit price, otherwise `ValueError`. |
| R-O5 | A new order requires sufficient stock, otherwise `ValueError`. Ordering exactly the available stock is permitted. |
| R-O6 | An invalid order must not change inventory or orders. |
| R-O7 | A successful order decreases stock by its quantity, stores its calculated total and enters PLACED status. |

## 2. Input domain

| Input | Type (spec scope) | Domain |
|---|---|---|
| `quantity` | integer | all integers (no fixed upper bound; limited by stock) |
| `unit_price` | integer cents | all integers (no upper bound stated) |
| stock of the SKU | integer | nonnegative integers |
| `order_id` | string | used before / not used before |
| `sku` | string | in the inventory / not in the inventory |
| `premium`, `coupon`, `express` | Boolean | passed on to pricing; see `pricing_ep_bva.md` |

Other input types are outside the required scope (spec §4) and are not tested. The spec gives
no format rules for strings, so empty or differently cased IDs and SKUs are not tested either.

The upper limit of `quantity` is not a constant: it is the **current** stock of the SKU. The
quantity and stock boundaries are therefore the same condition (`quantity` ≤ stock), examined
from both sides in 4.1 and 4.3.

## 3. Equivalence partitions

| Partition | Input | Range | Valid? | Expected | Req. |
|---|---|---|---|---|---|
| EP-Q0 | quantity | quantity ≤ 0 | invalid | `ValueError`, no change | R-O3, R-O6 |
| EP-Q1 | quantity | 1 ≤ quantity ≤ stock | valid | order placed | R-O5, R-O7 |
| EP-Q2 | quantity | quantity > stock | invalid | `ValueError`, no change | R-O5, R-O6 |
| EP-U0 | unit price | unit_price ≤ 0 | invalid | `ValueError`, no change | R-O4, R-O6 |
| EP-U1 | unit price | unit_price ≥ 1 | valid | order placed | R-O7 |
| EP-K0 | stock | stock = 0 | no order possible | `ValueError`, no change | R-O5, R-O6 |
| EP-K1 | stock | stock ≥ 1 | valid if quantity ≤ stock | order placed | R-O5, R-O7 |
| EP-I0 | order ID | already used | invalid | `ValueError`, no change | R-O1, R-O6 |
| EP-I1 | order ID | not used before | valid | order placed | R-O1, R-O7 |
| EP-A0 | SKU | not in the inventory | invalid | `ValueError`, no change | R-O2, R-O6 |
| EP-A1 | SKU | in the inventory | valid | order placed | R-O2, R-O7 |

Each invalid partition is tested with all other inputs valid, so that a failure points to one
rule and one invalid input cannot hide another. The only exception is BV-U4, explained below.

## 4. Boundary value analysis

All inputs are integers, so each boundary is tested with three values: just below, on, and just
above (3-value BVA). Boundaries: **0** for quantity and unit price (the largest invalid value)
and **current stock** for quantity (the largest valid value).

Every row uses a new `Bookstore` with the single SKU `A` and a new order ID. Expected total =
subtotal − discount + shipping, with subtotal = quantity × unit price (R-P1…R-P7). Flags are
False in 4.1–4.3, so there is no discount and shipping is 1,000 below 15,000.

### 4.1 Quantity

| ID | Stock | quantity | unit_price | Expected total | Stock after | Req. | Why |
|---|---|---|---|---|---|---|---|
| BV-Q1 | 5 | −1 | 2,000 | `ValueError` | 5 | R-O3, R-O6 | just below 0 |
| BV-Q2 | 5 | 0 | 2,000 | `ValueError` | 5 | R-O3, R-O6 | largest invalid value |
| BV-Q3 | 5 | 1 | 2,000 | 3,000 | 4 | R-O3, R-O7 | smallest valid value |
| BV-Q4 | 5 | 4 | 2,000 | 9,000 | 1 | R-O5, R-O7 | just below stock |
| BV-Q5 | 5 | 5 | 2,000 | **11,000** | **0** | R-O5, R-O7 | exactly the available stock |
| BV-Q6 | 5 | 6 | 2,000 | `ValueError` | 5 | R-O5, R-O6 | just above stock |

BV-Q2 is stronger than BV-Q1. With quantity −1 the subtotal is negative, so pricing raises
`ValueError` (R-P1) even if the quantity check is missing. With quantity 0 the subtotal is 0,
which is valid for pricing, so only the quantity check can reject the order.

### 4.2 Unit price

| ID | Stock | quantity | unit_price | Expected total | Stock after | Req. | Why |
|---|---|---|---|---|---|---|---|
| BV-U1 | 5 | 1 | −1 | `ValueError` | 5 | R-O4, R-O6 | just below 0 |
| BV-U2 | 5 | 1 | 0 | `ValueError` | 5 | R-O4, R-O6 | largest invalid value |
| BV-U3 | 5 | 1 | 1 | 1,001 | 4 | R-O4, R-O7 | smallest valid value |
| BV-U4 | 5 | −1 | −1 | `ValueError` | 5 | R-O3, R-O4, R-O6 | two negatives give subtotal +1 |

BV-U2 is stronger than BV-U1 for the same reason as above. BV-U4 combines two invalid values on
purpose: the subtotal is positive, so an implementation that only validates the subtotal would
accept the order and increase the stock.

### 4.3 Stock

The quantity is fixed at 1 and the stock is varied, to cover the lowest stock levels.

| ID | Stock | quantity | unit_price | Expected total | Stock after | Req. | Why |
|---|---|---|---|---|---|---|---|
| BV-K1 | 0 | 1 | 2,000 | `ValueError` | 0 | R-O5, R-O6 | SKU exists but is out of stock |
| BV-K2 | 1 | 1 | 2,000 | **3,000** | **0** | R-O5, R-O7 | last item can be sold |
| BV-K3 | 2 | 1 | 2,000 | 3,000 | 1 | R-O5, R-O7 | one item remains |

A stock of −1 is not tested because the spec guarantees nonnegative initial stock.

The limit is the current stock, not the initial stock. Two orders on the same object check this
(initial stock 5, unit price 2,000, order IDs O1 and O2):

| ID | First quantity | Second quantity | Expected for second order | Stock after | Req. | Why |
|---|---|---|---|---|---|---|
| BV-K4 | 3 | 1 | 3,000 | 1 | R-O5, R-O7 | just below the remaining 2 |
| BV-K5 | 3 | 2 | **5,000** | **0** | R-O5, R-O7 | exactly the remaining 2 |
| BV-K6 | 3 | 3 | `ValueError` | 2 | R-O5, R-O6 | above the remaining 2, below the initial 5 |

## 5. Order ID and SKU

These inputs are sets, not ranges, so they have partitions but no numeric boundaries.

### 5.1 Order ID (initial stock `{A: 5}`, unit price 2,000)

| ID | Situation | Expected | Req. |
|---|---|---|---|
| EP-I1a | O1 (quantity 1), then O2 (quantity 1) | both stored separately, stock 3 | R-O1, R-O7 |
| EP-I0a | O1 (quantity 1), then O1 again with the same data | `ValueError`, stock 4 | R-O1, R-O6 |
| EP-I0b | O1 (quantity 1), then O1 with quantity 2 | `ValueError`, stock 4, the first O1 record is unchanged | R-O1, R-O6 |
| EP-I0c | O1 (quantity 1), cancel O1, then O1 again | `ValueError`, stock 5, O1 stays CANCELLED | R-O1, R-O6 |
| EP-I1b | O1 rejected (quantity 0), then O1 with quantity 1 | accepted, stock 4 | R-O6, R-O7 |

EP-I0c is an interpretation: the spec does not mention reusing the ID of a cancelled order. We
treat it as a duplicate because the order still exists and CANCELLED is a terminal state, so
the record must not go back to PLACED. EP-I1b follows from R-O6: a rejected order is not
stored, so its ID is still unused.

### 5.2 SKU (initial stock `{A: 5, B: 3}`, unit price 2,000, quantity 1)

| ID | sku | Expected | Req. |
|---|---|---|---|
| EP-A1a | A | accepted, stock `{A: 4, B: 3}` (B is not affected) | R-O2, R-O7 |
| EP-A0a | Z | `ValueError` (not `KeyError`), stock `{A: 5, B: 3}`, Z is not added | R-O2, R-O6 |

BV-K1 is the related case in which the SKU exists but its stock is 0.

## 6. Representative (non-boundary) values

Initial stock 10. These rows also check that subtotal and flags reach the pricing function.

| ID | quantity | unit_price | premium | coupon | express | Expected total | Stock after | Partition |
|---|---|---|---|---|---|---|---|---|
| EP-1 | −5 | 2,000 | False | False | False | `ValueError` | 10 | EP-Q0 |
| EP-2 | 50 | 2,000 | False | False | False | `ValueError` | 10 | EP-Q2 |
| EP-3 | 3 | −500 | False | False | False | `ValueError` | 10 | EP-U0 |
| EP-4 | 3 | 2,000 | False | False | False | 7,000 | 7 | EP-Q1, EP-U1, EP-K1 |
| EP-5 | 3 | 2,000 | False | True | True | 7,200 | 7 | EP-Q1, coupon and express |
| EP-6 | 2 | 6,000 | True | False | False | 10,700 | 8 | EP-Q1, premium |
| EP-7 | 4 | 5,000 | False | False | False | 20,000 | 6 | EP-Q1, free shipping |
| EP-8 | 3 | 2,000 | False | True | False | 6,700 | 7 | EP-Q1, coupon only |
| EP-9 | 3 | 2,000 | False | False | True | 7,500 | 7 | EP-Q1, express only |

EP-8 and EP-9 were added on 16 Dec after the coverage analysis. EP-5 sets coupon and express
together, so it cannot show whether `place` passes the two flags in the right order (see
`evidence/coverage/orders_gap_analysis.md`).

The premium row avoids a subtotal of exactly 10,000. That threshold belongs to the pricing
design (BV-D5, BV-T5); using it here would mix a possible pricing defect into the orders tests.

## 7. Notes for implementation (13 Dec) and Phase B

- Every row becomes one pytest case with a new `Bookstore` object (fixture or local object). The
  row ID and requirement ID go in the test id / docstring for traceability.
- Successful rows check all of R-O7: stock after, stored total and status PLACED.
- `ValueError` rows use `pytest.raises(ValueError)` and then check R-O6: stock and orders are
  equal to a copy taken before the call. The order records are mutable, so the copy must be a
  `copy.deepcopy`. Error messages are not checked because the spec does not define them.
- The bold rows (BV-Q5, BV-K2, BV-K5) order exactly the available stock. Reading the code
  suggests the implementation uses `quantity >= stock` instead of `quantity > stock`, so these
  tests are expected to fail on the original code. This is a hypothesis only; the actual
  outcome will be recorded in `evidence/phaseB_original/` on 14 Dec before any fix.
- The starter suite only covers one EP-Q1 case (stock 5, quantity 2) and checks only the stock,
  so no boundary, invalid partition, stored total or status is tested for orders at baseline.
