# Orders – Defect reports

Author: Beşir (member B). Phase B, 15 Dec 2026.
Source of the failures: `evidence/phaseB_original/orders_failures.md` (original code, commit
`208ca76`, recorded on 14 Dec before any fix). Requirement IDs are defined in
`docs/test_design/orders_ep_bva.md` (R-O1 … R-O7) and
`docs/test_design/orders_state_transitions.md` (R-O8 … R-O12).

Each defect is corrected in its own commit. Results after each fix are recorded in
`evidence/phaseB_fixes/`.

## D-O1 – Ordering exactly the available stock is rejected

| Field | Value |
|---|---|
| Requirement | R-O5: "A new order requires … sufficient stock. Ordering exactly the available stock is permitted." Also R-O7 (a successful order decreases stock, stores the total, enters PLACED). |
| Location | `bookstore/orders.py`, `Bookstore.place`, line 13 |
| Severity | Major. The last units of every SKU can never be sold; a SKU with stock 1 cannot be ordered at all. |
| Reproducing tests | `tests/test_orders.py::test_place_valid_boundaries[BV-Q5_R-O5_R-O7]`<br>`tests/test_orders.py::test_place_valid_boundaries[BV-K2_R-O5_R-O7]`<br>`tests/test_orders.py::test_second_order_within_remaining_stock[BV-K5_R-O5_R-O7]` |
| Steps (BV-Q5) | `shop = Bookstore({'A': 5})`<br>`shop.place('O1', 'A', 5, 2000)` |
| Expected | Order accepted: status PLACED, stored total 11,000 (10,000 + shipping 1,000), stock of A = 0. |
| Actual | `ValueError: insufficient stock`; stock stays 5, no order stored. Same for stock 1 / quantity 1 (BV-K2) and for 2 of the remaining 2 (BV-K5). |
| Neighbouring values | One unit less is accepted (BV-Q4, BV-K3, BV-K4); one unit more is correctly rejected (BV-Q6, BV-K6). Only the boundary value itself is wrong. |
| Cause | Off-by-one relational operator: `if quantity >= self.stock[sku]` rejects `quantity == stock`. |
| Proposed correction | `if quantity > self.stock[sku]:` – reject only when the quantity is larger than the stock. |
| Fix commit | "Fix D-O1: allow ordering exactly the available stock" |

## D-O2 – A SHIPPED order can be cancelled

| Field | Value |
|---|---|
| Requirement | R-O8: "Only PLACED orders can be shipped or cancelled." R-O11: "SHIPPED and CANCELLED are terminal states. Invalid transitions raise ValueError and must not change state or inventory." |
| Location | `bookstore/orders.py`, `Bookstore.cancel`, line 29 |
| Severity | Critical. Goods that have already left the store are returned to stock, so the inventory reports units that do not exist, and the order record changes from SHIPPED to CANCELLED. |
| Reproducing test | `tests/test_orders.py::test_shipped_is_terminal[ST-I5_R-O8_R-O11]` |
| Steps | `shop = Bookstore({'A': 5})`<br>`shop.place('O1', 'A', 2, 2000)` → stock 3<br>`shop.ship('O1')` → SHIPPED, stock 3<br>`shop.cancel('O1')` |
| Expected | `ValueError`; status stays SHIPPED, stock stays 3. |
| Actual | No exception; status becomes CANCELLED and stock becomes 5. |
| Related cases that pass | ship on SHIPPED (ST-I4), ship on CANCELLED (ST-I7), cancel on CANCELLED (ST-I8). `ship` already uses the correct guard. |
| Cause | Wrong guard condition: `if order['status'] == 'CANCELLED'` rejects only CANCELLED, so SHIPPED is let through. The requirement is a whitelist (only PLACED), not a blacklist. |
| Proposed correction | `if order['status'] != 'PLACED':` – the same guard as in `ship` (line 23). |
| Fix commit | "Fix D-O2: reject cancelling orders that are not PLACED" |

## Not changed

- No test, requirement or assertion was changed to make a test pass.
- The baseline commit `208ca76` is unchanged; the original code can be checked out with
  `git checkout 208ca76 -- bookstore` (and restored with `git checkout main -- bookstore`).
- The pricing defect (premium threshold, R-P2) is reported and fixed separately by member A.
