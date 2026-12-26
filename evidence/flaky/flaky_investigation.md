# Phase C – Order-dependent test: demonstration, cause and repair

Prepared on 26 Dec 2026 (member B's task, planned for 21–22 Dec).
Environment: Python 3.12.10, pytest 8.4.2, Windows 11.

## 1. Demonstration

`demos/flaky/demo_before.py` contains three tests that share one module-level object:

```python
SHOP = Bookstore({'A': 5})  # mutable state shared by all tests
```

| Test | What it does | Effect on the shared stock |
|---|---|---|
| `test_cancel_restores_stock` | places 2, cancels, asserts stock == 5 | none (5 → 3 → 5) |
| `test_ship_keeps_stock_reduced` | places 2, ships, asserts stock is 2 lower | leaves it at 3 |
| `test_unknown_order_id` | ships an unknown ID, expects `KeyError` | none |

## 2. Results

Command: `python demos/flaky/run_demo.py`. Every run is a new pytest process. The random order comes
from a small plugin (`shuffle_plugin.py`) with a fixed seed per run, so each order can be repeated.

| Series | Version | Order | Runs | Passed | Failed | Log |
|---|---|---|---|---|---|---|
| 1 | before | file order | 10 | 10 | 0 | `1_before_file_order.txt` |
| 2 | before | random, seeds 1–20 | 20 | **8** | **12** | `2_before_random_order.txt` |
| 3 | after | random, the same seeds 1–20 | 20 | **20** | **0** | `3_after_random_order.txt` |

The outcome and the test order of every single run are listed in `summary.txt`.

## 3. Cause

In all 12 failed runs only `test_cancel_restores_stock` fails, with `assert 3 == 5`, and in all 12
`test_ship_keeps_stock_reduced` ran before it. In all 8 passing runs the order of these two tests is
the other way round. `test_unknown_order_id` has no influence.

The assertion `stock == 5` silently assumes that nobody has used the store before. The code under
test is correct; the test depends on state left behind by another test.

Series 1 shows why this is easy to miss: pytest normally runs tests in file order, so the problem
stays hidden. It appears when tests are reordered, renamed, run in parallel or run in a random order.

## 4. Repair

Isolation: `demo_after.py` replaces the shared object with a fixture that builds a new store for
every test. The calls and the assertions are unchanged.

```python
@pytest.fixture
def shop():
    return Bookstore({'A': 5})
```

With the same 20 orders, all runs pass. Re-running failed tests or fixing the order would only have
hidden the cause.

## 5. The final suite

- The demonstration is **not** part of the final suite. It is outside `tests/`, and its file names do
  not match `test_*.py`, so a plain `python -m pytest` (as used in CI) does not collect it: 107 tests
  before and after adding the demo.
- `tests/test_orders.py` uses the repaired pattern: every test builds a new `Bookstore`.
- We checked this by running the final suite in 20 random orders with the same plugin: 107 passed in
  every run (`final_suite_random_order.txt`).

## 6. Limits

The random orders are generated from fixed seeds, so the experiment itself is repeatable. The failure
rate (12 of 20) belongs to these seeds; with two tests whose relative order decides the result, about
half of all random orders fail. Other causes of flaky tests (time, network, concurrency) do not occur
in this application and were not demonstrated.
