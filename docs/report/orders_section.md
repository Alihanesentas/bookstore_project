# Report draft – Orders (member B)

Draft of 26 Dec 2026 (catch-up for the 23 Dec task). This is the orders part of the final report; it
will be merged with the pricing part (member A) and the joint sections. All results come from the
files named in "Evidence" at the end.

## 1. Orders: test design

### 1.1 Scope and oracle

`Bookstore` keeps the stock and the orders and has three operations: `place`, `ship` and `cancel`. The
only oracle was section 4 of the project brief. Quantities and prices are integers, order IDs and
SKUs are strings; other types are out of scope.

| ID | Requirement |
|---|---|
| R-O1 | A new order requires a unique order ID. |
| R-O2 | A new order requires an existing SKU. |
| R-O3 | A new order requires a positive quantity. |
| R-O4 | A new order requires a positive unit price. |
| R-O5 | A new order requires sufficient stock. Ordering exactly the available stock is permitted. |
| R-O6 | An invalid order raises `ValueError` and changes neither inventory nor orders. |
| R-O7 | A successful order decreases stock, stores its total and enters PLACED. |
| R-O8 | Only PLACED orders can be shipped or cancelled. |
| R-O9 | Shipping changes the status to SHIPPED without changing stock. |
| R-O10 | Cancellation changes the status to CANCELLED and restores the stock exactly once. |
| R-O11 | SHIPPED and CANCELLED are terminal. Invalid transitions raise `ValueError` and change nothing. |
| R-O12 | Shipping or cancelling an unknown order ID raises `KeyError`. |

### 1.2 Equivalence partitioning

| Input | Valid partition | Invalid partitions |
|---|---|---|
| Quantity | 1 … current stock | ≤ 0; > current stock |
| Unit price | ≥ 1 | ≤ 0 |
| Stock of the SKU | ≥ 1 (if quantity ≤ stock) | 0 (no order possible) |
| Order ID | not used before | already used |
| SKU | in the inventory | not in the inventory |

Each invalid partition is tested with all other inputs valid, so one invalid input cannot hide
another. The only exception is BV-U4 (quantity −1 and price −1): the subtotal is then +1, so a
program that validates only the subtotal would accept the order.

### 1.3 Boundary value analysis

Three-value BVA. The upper limit of the quantity is not a constant but the **current** stock.

| Boundary | Below | On | Above |
|---|---|---|---|
| Quantity 0 | −1 → `ValueError` (BV-Q1) | 0 → `ValueError` (BV-Q2) | 1 → accepted (BV-Q3) |
| Quantity = stock (5) | 4 → accepted (BV-Q4) | **5 → accepted, stock 0 (BV-Q5)** | 6 → `ValueError` (BV-Q6) |
| Unit price 0 | −1 → `ValueError` (BV-U1) | 0 → `ValueError` (BV-U2) | 1 → accepted, total 1,001 (BV-U3) |
| Stock, quantity 1 | 0 → `ValueError` (BV-K1) | **1 → accepted, stock 0 (BV-K2)** | 2 → accepted (BV-K3) |
| Remaining stock 2 after a first order | 1 → accepted (BV-K4) | **2 → accepted, stock 0 (BV-K5)** | 3 → `ValueError` (BV-K6) |

The value 0 is a stronger test than −1. With −1 the subtotal is negative and the pricing module
raises `ValueError` even if the check in `place` is missing. With 0 only the check in `place` can
reject the order.

### 1.4 State-transition table

| Current state | `place(id)` | `ship(id)` | `cancel(id)` |
|---|---|---|---|
| NONE (unknown ID) | **PLACED**, stock − q (ST-V1) | `KeyError` (ST-I1) | `KeyError` (ST-I2) |
| PLACED | `ValueError` (ST-I3) | **SHIPPED**, stock unchanged (ST-V2) | **CANCELLED**, stock + q (ST-V3) |
| SHIPPED | `ValueError` (ST-I6) | `ValueError` (ST-I4) | `ValueError` (**ST-I5**) |
| CANCELLED | `ValueError` (ST-I9) | `ValueError` (ST-I7) | `ValueError` (ST-I8) |

q = quantity of the order. The table has 12 cells: 3 valid and 9 invalid transitions. Every cell has
a test. For invalid cells the test also checks that status, stock and stored orders are unchanged.
ST-I8 checks "exactly once": a second cancel must not return the stock again.

Four further cases use several orders or a rejected order (ST-M1 to ST-M4). For example, ST-M1
cancels one of two orders and expects 5 − 3 − 1 + 3 = 4 units, which distinguishes "return this
order's quantity" from "reset to the initial stock".

**Interpretation:** the brief does not say whether the ID of a cancelled order can be used again. We
treat it as a duplicate (ST-I9), because the order still exists and CANCELLED is a terminal state.

### 1.5 Test implementation

`tests/test_orders.py` contains 47 tests. Every test builds a new `Bookstore`, through a fixture or
directly, so no test depends on another. For invalid calls a helper takes a deep copy of stock and
orders, expects the exception with `pytest.raises`, and compares the state afterwards (R-O6, R-O11).

| Group | Tests |
|---|---|
| BVA quantity, unit price, stock (BV-Q, BV-U, BV-K) | 16 |
| Order ID partitions (EP-I) | 5 |
| SKU partitions (EP-A) | 2 |
| Representative values, flags passed to pricing (EP-1 to EP-9) | 9 |
| Valid transitions (ST-V1 to ST-V3) | 3 |
| Invalid transitions (ST-I1 to ST-I8; ST-I9 is the same test as EP-I0c) | 8 |
| Several orders (ST-M1 to ST-M4) | 4 |
| **Total** | **47** |

EP-8 and EP-9 were added in Phase B. The first version of the suite had 45 orders tests.

## 2. Orders: defects D-O1 and D-O2

On the original code (`208ca76`), 41 of the 45 orders tests passed and 4 failed.

| Failing test | Steps | Expected | Actual |
|---|---|---|---|
| BV-Q5 | stock 5, place 5 | PLACED, stock 0 | `ValueError: insufficient stock` |
| BV-K2 | stock 1, place 1 | PLACED, stock 0 | `ValueError: insufficient stock` |
| BV-K5 | stock 5, place 3, place 2 | second order PLACED, stock 0 | `ValueError: insufficient stock` |
| ST-I5 | stock 5, place 2, ship, cancel | `ValueError`, SHIPPED, stock 3 | no exception, CANCELLED, stock 5 |

| Field | Defect D-O1 | Defect D-O2 |
|---|---|---|
| Summary | Ordering exactly the available stock is rejected. | A SHIPPED order can be cancelled. |
| Requirement | R-O5, R-O7 | R-O8, R-O11 |
| Location | `bookstore/orders.py`, line 14 (original code) | `bookstore/orders.py`, line 30 (original code) |
| Reproducing tests | BV-Q5, BV-K2, BV-K5 | ST-I5 |
| Impact | The last units of a product can never be sold. | Shipped goods return to stock, so the inventory shows units that do not exist. |
| Cause | Wrong relational operator: `quantity >= stock` | Guard rejects only CANCELLED instead of everything except PLACED |
| Correction | `quantity > stock`, commit `e8d26f0` | `status != 'PLACED'` (as in `ship`), commit `ec6f45e` |
| Result | 44 of 45 orders tests pass | 45 of 45 orders tests pass |

Each fix was committed separately, and the tests were run after each one. No test was changed.
The starter suite found neither defect: it places 2 of 5 units and never calls `ship` or `cancel`.

## 3. Flaky-test investigation

The demonstration (`demos/flaky/demo_before.py`) has three tests that share one `Bookstore` object. One
test ships an order and leaves the stock at 3. Another test cancels its order and asserts that the
stock is 5, which is only true if it runs first.

| Series | Order | Runs | Passed | Failed |
|---|---|---|---|---|
| Before the repair | file order | 10 | 10 | 0 |
| Before the repair | random, seeds 1–20 | 20 | 8 | 12 |
| After the repair | random, the same seeds | 20 | 20 | 0 |

- **Cause:** shared mutable state. In all 12 failed runs the shipping test ran before the cancelling
  test, and the failure was always `assert 3 == 5`. The application code is correct.
- **Why it stays hidden:** pytest runs tests in file order, and in that order every run passed.
- **Repair:** isolation. A fixture creates a new store for every test. The calls and the assertions are
  unchanged.
- **Final suite:** the demonstration is outside `tests/` and is not collected by pytest or CI. We also
  ran the final suite in 20 random orders; all 107 tests passed every time.

## Evidence

| Topic | File |
|---|---|
| Full test designs | `docs/test_design/orders_ep_bva.md`, `docs/test_design/orders_state_transitions.md` |
| Test-to-requirement mapping | `docs/traceability/traceability.md` |
| Failures on the original code | `evidence/phaseB_original/orders_failures.md`, `orders_pytest_v.txt` |
| Defect reports and results after each fix | `docs/defects/orders_defects.md`, `evidence/phaseB_fixes/orders_fixes.md` |
| Flaky-test investigation | `evidence/flaky/flaky_investigation.md`, `summary.txt` |
