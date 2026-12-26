"""DEMONSTRATION ONLY - the same tests after the repair.

The only change is isolation: a fixture builds a new store for every test. The calls and the
assertions are the same as in demo_before.py.
"""

import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({'A': 5})


def test_cancel_restores_stock(shop):
    shop.place('O1', 'A', 2, 2_000)
    shop.cancel('O1')
    assert shop.stock['A'] == 5


def test_ship_keeps_stock_reduced(shop):
    before = shop.stock['A']
    shop.place('O2', 'A', 2, 2_000)
    shop.ship('O2')
    assert shop.stock['A'] == before - 2


def test_unknown_order_id(shop):
    with pytest.raises(KeyError):
        shop.ship('X')
