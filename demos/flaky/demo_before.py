"""DEMONSTRATION ONLY - order-dependent tests (before the repair).

All tests share one module-level store, so each test sees what earlier tests left behind.
They pass in file order, but `test_cancel_restores_stock` fails whenever
`test_ship_keeps_stock_reduced` runs before it.

The file name does not match pytest's `test_*.py` pattern, so neither a plain `pytest` run nor CI
collects it. Run it with demos/flaky/run_demo.py.
"""

import pytest

from bookstore.orders import Bookstore

SHOP = Bookstore({'A': 5})  # the cause: mutable state shared by all tests


def test_cancel_restores_stock():
    SHOP.place('O1', 'A', 2, 2_000)
    SHOP.cancel('O1')
    assert SHOP.stock['A'] == 5  # only true if no other test has used stock yet


def test_ship_keeps_stock_reduced():
    before = SHOP.stock['A']
    SHOP.place('O2', 'A', 2, 2_000)
    SHOP.ship('O2')
    assert SHOP.stock['A'] == before - 2  # leaves the shared stock at 3


def test_unknown_order_id():
    with pytest.raises(KeyError):
        SHOP.ship('X')
