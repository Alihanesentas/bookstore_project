# Online Bookstore – Test Engineering Project Report

<!-- cover -->

Repository: https://github.com/Alihanesentas/bookstore_project

The original code is commit `208ca76`. File names in this report refer to the submitted ZIP and to the repository.

## 1. Setup and baseline

The original starter code is commit `208ca76`. On this code the two starter tests passed. Statement
coverage was 60.0 % (30/50) and branch coverage 42.3 % (11/26); the terminal shows the combined value 54 %.

**Tool failure:** on member A's machine the Homebrew build of Python 3.12 returned an empty macOS
version, so `python3.12 -m venv` could not install pip. We used a uv-managed Python 3.12.13 instead
(`evidence/baseline/setup_troubleshooting.md`). Member B used Python 3.12.10 on Windows with the normal
setup. CI uses Python 3.12 on Ubuntu. The results were the same on all three systems.

**Procedure.** We designed the tests from section 4 of the project brief, ran them on the original code, recorded
every failure, and only then corrected the defects, each in its own commit. No assertion was weakened
and no supplied test was changed.

## 2. Test design: pricing

### 2.1 Scope and oracle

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

### 2.2 Equivalence partitioning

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

### 2.3 Boundary value analysis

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

### 2.4 Decision tables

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

### 2.5 Test implementation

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

## 3. Test design: orders

### 3.1 Scope and oracle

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

### 3.2 Equivalence partitioning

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

### 3.3 Boundary value analysis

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

### 3.4 State-transition table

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

### 3.5 Test implementation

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

## 4. Traceability

The final suite has 107 tests: 58 pricing, 47 orders and the 2 starter tests. They cover all 19
requirements (R-P1 to R-P7, R-O1 to R-O12). No requirement is without a test and no test is without a
requirement. The requirement ID is part of the test ID or docstring, and the full table is generated from
the suite (`docs/traceability/traceability.md`).

| Requirement | Text (short) | Tests | pricing | orders | starter | Defect reproduced by these tests |
|---|---|---|---|---|---|---|
| R-P1 | A negative subtotal raises ValueError. Zero is a valid subtotal. | 17 | 17 | 0 | 0 | – |
| R-P2 | Premium: 15% discount when subtotal ≥ 10,000, otherwise 10%. | 11 | 11 | 0 | 0 | D-P1 |
| R-P3 | Non-premium: 5% with a coupon, otherwise 0%. Premium and coupon do not stack. | 9 | 9 | 0 | 0 | D-P1 |
| R-P4 | Shipping is free when subtotal ≥ 15,000. | 11 | 11 | 0 | 0 | – |
| R-P5 | Below 15,000: premium 500; non-premium express 1,500; other 1,000. | 11 | 10 | 0 | 1 | – |
| R-P6 | Total = subtotal − discount + shipping; discount rounded down to whole cents. | 8 | 8 | 0 | 0 | D-P1 |
| R-P7 | Shipping eligibility is based on the original subtotal. | 2 | 2 | 0 | 0 | – |
| R-O1 | A new order requires a unique order ID. | 6 | 0 | 6 | 0 | – |
| R-O2 | A new order requires an existing SKU. | 2 | 0 | 2 | 0 | – |
| R-O3 | A new order requires a positive quantity. | 5 | 0 | 5 | 0 | – |
| R-O4 | A new order requires a positive unit price. | 5 | 0 | 5 | 0 | – |
| R-O5 | A new order requires sufficient stock; exactly the available stock is permitted. | 10 | 0 | 10 | 0 | D-O1 |
| R-O6 | An invalid order raises ValueError and changes neither inventory nor orders. | 17 | 0 | 17 | 0 | – |
| R-O7 | A successful order decreases stock, stores its total and enters PLACED. | 19 | 0 | 18 | 1 | D-O1 |
| R-O8 | Only PLACED orders can be shipped or cancelled. | 4 | 0 | 4 | 0 | D-O2 |
| R-O9 | Shipping changes the status to SHIPPED without changing stock. | 3 | 0 | 3 | 0 | – |
| R-O10 | Cancellation changes the status to CANCELLED and restores stock exactly once. | 4 | 0 | 4 | 0 | – |
| R-O11 | SHIPPED and CANCELLED are terminal; invalid transitions raise ValueError, no change. | 6 | 0 | 6 | 0 | D-O2 |
| R-O12 | Shipping or cancelling an unknown order ID raises KeyError. | 3 | 0 | 3 | 0 | – |

A test usually checks more than one requirement, so the column "Tests" adds up to more than the number of tests.

## 5. Defects

We found three defects. Together, nine tests failed on the original code (five for pricing, four for orders).
The starter suite found none of them.

### 5.1 Pricing: D-P1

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

### 5.2 Orders: D-O1 and D-O2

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

## 6. Coverage

Statement and branch coverage were calculated separately from the counts in `coverage.xml`, on the
corrected code. The fixes did not change the number of statements or branches.

| Suite | File | Statements | Branch outcomes |
|---|---|---|---|
| Starter (2 tests) | `pricing.py` | 15/23 = 65.2 % | 8/16 = 50.0 % |
| | `orders.py` | 15/27 = 55.6 % | 3/10 = 30.0 % |
| | **Total** | **30/50 = 60.0 %** | **11/26 = 42.3 %** |
| Extended (105 and 107 tests) | `pricing.py` | 23/23 = 100 % | 16/16 = 100 % |
| | `orders.py` | 27/27 = 100 % | 10/10 = 100 % |
| | **Total** | **50/50 = 100 %** | **26/26 = 100 %** |

**Missed by the starter suite:** every `raise` statement, all discounts and special shipping fees, and
the complete methods `ship` and `cancel`. The tests from our Phase A designs reached all of them, so no
test had to be added only for coverage.

**Targeted tests:** we also looked for behaviour that is executed but not checked. In the 105-test suite
`coupon` and `express` always had the same value when they were passed through `place`. Swapping the two
arguments in a temporary copy was not detected, although coverage was 100 %. We added EP-8 (coupon only)
and EP-9 (express only), which detect the swap. The suite then had 107 tests.

**Remaining gaps:** no statement or branch is missed. The return value of `place` is executed but not
checked (see the mutation section). Inputs outside the scope of the brief are not tested.

**Coverage did not show the defects.** We ran the original code with the 105-test suite, but without the
nine tests that had failed on it. Statement and branch coverage were both 100 % and all 96 remaining tests
passed, although all three defects were still present (`evidence/coverage/coverage_analysis.md`).

## 7. Mutation experiment

**Procedure.** The baseline is the corrected code with a passing suite. For every run a script exports the
commit into a new temporary folder, changes one line, runs pytest and records the result. So only one
mutant is active at a time and no mutant was ever committed. Each mutant was run against both suites.

| ID | File:line | Original → modified | Starter | Extended | Classification (extended) | Killed by |
|---|---|---|---|---|---|---|
| M1 | pricing.py:4 | `subtotal >= 10000` → `subtotal > 10000` | survived | 5 failed | killed | BV-D5, BV-D8, BV-T5, DC1, DC2 |
| M2 | pricing.py:16 | `subtotal >= 15000` → `subtotal > 15000` | survived | 9 failed | killed | BV-S4, BV-S7, BV-S9, BV-T8, BV-T9, SC1–SC4 |
| M3 | pricing.py:19 | `return 500` → `return 1000` | survived | 8 failed | killed | BV-S6, BV-T3–BV-T6, SC5, SC6, orders EP-6 |
| M4 | pricing.py:22 | `return 1000` → `return 1500` | **killed** | 20 failed | killed | starter `test_standard_shipping`, BV-S2, BV-S3 and 17 others |
| M5 | orders.py:14 | `quantity > stock` → `quantity >= stock` | survived | 3 failed | killed | BV-Q5, BV-K2, BV-K5 |
| M6 | orders.py:30 | `status != 'PLACED'` → `status == 'PLACED'` | survived | 7 failed | killed | ST-V3, ST-I5, ST-I7, ST-I8, ST-M1, ST-M3, EP-I0c |
| M7 | orders.py:12 | first `or` → `and` | survived | 4 failed | killed | EP-A0a, BV-Q2, EP-I1b, ST-M4 |
| M8 | orders.py:12 | second `or` → `and` | survived | 4 failed | killed | BV-Q2, BV-U2, EP-I1b, ST-M4 |

Mutation score = killed / (killed + non-equivalent survived) × 100. Equivalent: 0, invalid: 0, timeout: 0.

| Suite | Killed | Survived | Mutation score |
|---|---|---|---|
| Starter | 1 | 7 | 1/8 = **12.5 %** |
| Extended | 8 | 0 | 8/8 = **100 %** |

**Surviving mutants and additional tests.** No mutant of M1–M8 survived the extended suite. To look for
weaknesses that our own eight mutants do not show, we generated 71 single-change mutants
automatically (some are identical to M1–M8). 70 were killed and one survived: `return total` → `return None` in `place`
(orders.py:20). This mutant is **not equivalent**, because `place` returns a different value. We
deliberately did not add a test for it: the brief only requires that a successful order *stores* its total, which
is tested. A test of the return value would take the expected result from the implementation instead of the
specification. If the return value were specified, this assertion would kill the mutant:
`assert shop.place('O1', 'A', 1, 2000) == shop.orders['O1']['total']`.
The sweep is reported separately and is not part of the score above.

**Coverage and mutation score.** Coverage shows which code was executed; the mutation score shows whether
the tests notice a change in it. The starter suite executes the mutated line of six of the eight mutants
but kills only one of them.

## 8. Continuous integration

The supplied workflow runs on every push and pull request. It uses one Ubuntu runner, installs Python 3.12 and
the packages from `requirements.txt`, runs the whole suite with statement and branch coverage, and uploads
`coverage.xml` as an artifact, even if tests fail (`if: always()`). It does not enforce a minimum coverage. We
did not change the workflow.

| Run | Code | Result | Tests |
|---|---|---|---|
| [50792213720](https://github.com/Alihanesentas/bookstore_project/actions/runs/50792213720) | corrected code (`cb38ce1`) | success | 107 passed |
| [51816689452](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816689452) | temporary fault (`c5247ad`) | **failure** | 2 failed, 105 passed |
| [51816751662](https://github.com/Alihanesentas/bookstore_project/actions/runs/51816751662) | fault reverted (`6d176e4`) | success | 107 passed |

The temporary fault calculated shipping from the discounted subtotal, which violates R-P7. The log
shows two failed tests, BV-T8 and BV-T9, with totals that are 1,000 and 500 cents too high. The requirement ID in
the test names points directly to the broken rule. Coverage was 100 % in the red run as well.

<!-- screenshots -->

## 9. Flaky-test investigation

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

## 10. Conclusion

**Which tests were most effective?** The exact-boundary tests and the invalid state transitions. They found
all three defects: premium discount at 10,000 (D-P1), ordering exactly the available stock (D-O1) and
cancelling a SHIPPED order (D-O2). In the mutation experiment every one of
the eight mutants was killed by at least one boundary or state-transition test. Values in the middle of a
partition found none of the defects.

**Did high coverage guarantee fault detection?** No. We saw this in four cases with a suite that reaches
100 % statement and branch coverage: the original code with all three defects passed 96 tests when the nine failing tests were
left out; swapped `coupon` and `express` arguments were not detected by 105 tests; the mutant
`return None` still survives; and the red CI run also reported 100 %.

**How did CI support regression testing?** Every push ran the complete suite in a clean environment,
independent of our own machines. The temporary fault was reported without anyone starting the tests, and
the log was enough to locate it. CI only reports, however: the faulty commit was already on `main`.

**Which limitations remain?**

- The eight mutants were chosen by us, and the 71 generated ones use a fixed list of operators. Neither
  result proves that the code has no defects.
- Two points of the brief needed interpretation or are not specified: reusing the ID of a cancelled order (we
  expect `ValueError`) and the return value of `place` (not tested).
- Input types outside the brief, concurrent use and performance were not tested.
- CI uses one operating system and one Python version, and package versions are ranges, not fixed.

## 11. Contribution statement

Based on the responsibilities in our plan and the commit history.

| Work | Member |
|---|---|
| Baseline, pricing designs (EP/BVA, decision tables), 58 pricing tests, defect D-P1 and its fix | Alihan |
| Orders designs (EP/BVA, state transitions), 47 orders tests, defects D-O1 and D-O2 and their fixes | Beşir |
| Coverage before/after, mutants M1–M4 | Alihan |
| Coverage gaps and targeted tests, mutants M5–M8, combined mutation analysis and sweep | Beşir |
| Traceability table, workflow analysis, the three CI runs, cross-reading of the orders tests | Alihan |
| Flaky-test demonstration, repair and repeated runs | Beşir |
| Report | pricing part: Alihan; orders part, flaky part and draft of the joint sections: Beşir; final version: Alihan |

## Appendix A. Running the final tests

Use Python 3.12 and run the commands from the project directory (the one with `requirements.txt`).

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Expected result: 107 passed, 50/50 statements and 26/26 branch outcomes. `README.md` also describes how to
create a virtual environment and how to repeat the mutation and flaky-test experiments. The mutation scripts
need the Git repository, because they export a commit for every run.

## Appendix B. Evidence

| Topic | File |
|---|---|
| Baseline, tool failure | `evidence/baseline/` |
| Full test designs | `docs/test_design/` |
| Full list of tests with design rows and requirements | `docs/traceability/traceability.md` |
| Failures on the original code | `evidence/phaseB_original/` |
| Defect reports, results after each fix | `docs/defects/`, `evidence/phaseB_fixes/` |
| Coverage reports and analysis | `evidence/coverage/` |
| Mutants, scripts, results and one log per run | `evidence/mutation/` |
| CI logs, summaries and screenshots | `evidence/ci/` |
| Flaky-test demonstration and logs | `demos/flaky/`, `evidence/flaky/` |
