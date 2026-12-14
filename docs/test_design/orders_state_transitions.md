# Orders – State-Transition Table (order lifecycle)

Phase A design for `bookstore/orders.py` (`Bookstore.place`, `Bookstore.ship`,
`Bookstore.cancel`). Author: Beşir (member B).
Oracle: section 4 "Authoritative functional requirements" of the project instructions, **not**
the supplied implementation. Requirement IDs R-O1 … R-O7 are defined in
[`orders_ep_bva.md`](orders_ep_bva.md); this design adds R-O8 … R-O12.

## 1. Requirements under test

| ID | Requirement (from spec §4, Inventory and order lifecycle) |
|---|---|
| R-O8 | Only PLACED orders can be shipped or cancelled. |
| R-O9 | Shipping changes the status to SHIPPED without changing stock. |
| R-O10 | Cancellation changes the status to CANCELLED and restores the reserved stock exactly once. |
| R-O11 | SHIPPED and CANCELLED are terminal states. Invalid transitions raise `ValueError` and must not change state or inventory. |
| R-O12 | Shipping or cancelling an unknown order ID raises `KeyError`. |

R-O1 (unique order ID) and R-O7 (a successful order enters PLACED) also appear below, because
they decide what `place` does for an ID that already exists.

## 2. States and events

States of one order ID:

| State | Meaning |
|---|---|
| **NONE** | No order with this ID exists (never placed, or the attempt was rejected – R-O6). |
| **PLACED** | Order accepted, its quantity is reserved from stock. |
| **SHIPPED** | Terminal. Stock stays reduced. |
| **CANCELLED** | Terminal. The reserved quantity has been returned to stock. |

Events: `place(id, …)` with otherwise valid data, `ship(id)`, `cancel(id)`.

```
            place               ship
  NONE ────────────▶ PLACED ────────────▶ SHIPPED
                       │
                       │ cancel
                       ▼
                   CANCELLED
```

Every arrow not drawn above is an invalid transition.

## 3. State-transition table

Each cell gives: next state / effect on stock / exception. `q` = quantity of the order.

| Current state | `place(id)` | `ship(id)` | `cancel(id)` |
|---|---|---|---|
| NONE | **PLACED**, stock − q (R-O7) | `KeyError`, no change (R-O12) | `KeyError`, no change (R-O12) |
| PLACED | `ValueError`, no change (R-O1) | **SHIPPED**, stock unchanged (R-O9) | **CANCELLED**, stock + q (R-O10) |
| SHIPPED | `ValueError`, no change (R-O1) | `ValueError`, no change (R-O11) | `ValueError`, no change (R-O11) |
| CANCELLED | `ValueError`, no change (R-O1) | `ValueError`, no change (R-O11) | `ValueError`, no change (R-O11) |

The table has 4 × 3 = 12 cells: 3 valid transitions and 9 invalid ones. "No change" means the
status of the order, all stock levels and the set of stored orders stay as they were.
The `place` column for an existing ID is the same rule as EP-I0a / EP-I0c in `orders_ep_bva.md`;
the spec does not mention reusing an ID, so we keep the stored order and raise `ValueError`.

## 4. Test cases

Every case uses a new `Bookstore({'A': 5})`, unit price 2,000, and reaches its start state
through valid calls only. "Stock" is the stock of `A` after the last step.

### 4.1 Valid transitions (every valid cell, 0-switch coverage)

| ID | Start state | Steps | Expected status | Stock | Req. |
|---|---|---|---|---|---|
| ST-V1 | NONE | `place('O1', 'A', 2)` | PLACED | 3 | R-O7 |
| ST-V2 | PLACED | `place` q=2, `ship('O1')` | SHIPPED | 3 (unchanged) | R-O8, R-O9 |
| ST-V3 | PLACED | `place` q=2, `cancel('O1')` | CANCELLED | 5 (restored) | R-O8, R-O10 |

### 4.2 Invalid transitions (every invalid cell)

| ID | Start state | Invalid event | Expected | Status after | Stock | Req. |
|---|---|---|---|---|---|---|
| ST-I1 | NONE | `ship('X')` | `KeyError` | – (no order) | 5 | R-O12 |
| ST-I2 | NONE | `cancel('X')` | `KeyError` | – (no order) | 5 | R-O12 |
| ST-I3 | PLACED | `place('O1', …)` again | `ValueError` | PLACED | 3 | R-O1, R-O6 |
| ST-I4 | SHIPPED | `ship('O1')` | `ValueError` | SHIPPED | 3 | R-O11 |
| ST-I5 | SHIPPED | `cancel('O1')` | `ValueError` | **SHIPPED** | **3** | R-O8, R-O11 |
| ST-I6 | SHIPPED | `place('O1', …)` again | `ValueError` | SHIPPED | 3 | R-O1, R-O11 |
| ST-I7 | CANCELLED | `ship('O1')` | `ValueError` | CANCELLED | 5 | R-O8, R-O11 |
| ST-I8 | CANCELLED | `cancel('O1')` | `ValueError` | CANCELLED | 5 (not 7) | R-O10, R-O11 |
| ST-I9 | CANCELLED | `place('O1', …)` again | `ValueError` | CANCELLED | 5 | R-O1, R-O11 |

ST-I8 checks "restores the reserved stock exactly once": a second cancel must not add the
quantity again. ST-I9 is the same case as EP-I0c in `orders_ep_bva.md`.

ST-I5 is bold because reading the code suggests that `cancel` only rejects CANCELLED orders, so a
SHIPPED order could be cancelled and its stock returned. This is a hypothesis only; the actual
outcome will be recorded in `evidence/phaseB_original/` on 14 Dec before any fix.

### 4.3 Cases with more than one order

R-O9, R-O10 and R-O11 talk about *the* order. These cases check that a transition only affects
its own order and that cancellation returns the reserved quantity, not the initial stock.

| ID | Steps | Expected | Req. |
|---|---|---|---|
| ST-M1 | `place('O1','A',3)`, `place('O2','A',1)`, `cancel('O1')` | stock 4 (5 − 3 − 1 + 3); O1 CANCELLED; O2 PLACED | R-O10 |
| ST-M2 | `place('O1','A',2)`, `place('O2','A',1)`, `ship('O1')` | stock 2; O1 SHIPPED; O2 PLACED | R-O9 |
| ST-M3 | `place('O1','A',2)`, `place('O2','A',1)`, `ship('O1')`, `cancel('O2')` | stock 3; O1 SHIPPED; O2 CANCELLED | R-O9, R-O10 |
| ST-M4 | `place('O1','A',0)` is rejected, then `ship('O1')` | `KeyError` (the rejected order was not stored) | R-O6, R-O12 |

ST-M1 tells "restore the order's quantity" apart from "reset to the initial stock" (which would
give 5). ST-M4 connects R-O6 with the NONE state: a rejected ID behaves like an unknown ID.

## 5. Coverage of the design

| Criterion | Covered by |
|---|---|
| All states | NONE, PLACED, SHIPPED, CANCELLED are each reached (4.1) |
| All valid transitions (0-switch) | ST-V1, ST-V2, ST-V3 |
| All invalid cells of the table | ST-I1 … ST-I9 (9 of 9) |
| Both terminal states, both events | ST-I4, ST-I5, ST-I7, ST-I8 |
| Exceptions | `KeyError` (ST-I1, ST-I2, ST-M4), `ValueError` (ST-I3 … ST-I9) |

All 3 + 9 = 12 cells of the table have a test. Longer paths are not needed: after one step
into SHIPPED or CANCELLED no further transition is valid, so 1-switch paths
(e.g. place → ship → cancel) are exactly the invalid cases in 4.2.

## 6. Notes for implementation (13 Dec)

- Each case gets a new `Bookstore` object from a fixture, so no test depends on another.
- Invalid cases use `pytest.raises(ValueError)` or `pytest.raises(KeyError)` and then compare
  stock and orders with a `copy.deepcopy` taken just before the invalid call.
- Status is read from `shop.orders[id]['status']`, because the spec does not define another
  way to read it.
