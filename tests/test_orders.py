"""Tests for bookstore/orders.py derived from the Phase A designs.

Expected values come from the specification (section 4 of the project brief), not from the
implementation. Each test id names the design row it implements and the requirement(s) it
checks, so `pytest -v` output doubles as the traceability record:

    BV-xx / EP-x  -> docs/test_design/orders_ep_bva.md
    ST-xx         -> docs/test_design/orders_state_transitions.md
    R-O1 .. R-O7  -> requirement IDs defined in orders_ep_bva.md
    R-O8 .. R-O12 -> requirement IDs defined in orders_state_transitions.md

`Bookstore` keeps state (stock and orders), so every test builds a new object, either through
the `shop` fixture or directly. No object is shared between tests.
"""

import copy

import pytest

from bookstore.orders import Bookstore

PRICE = 2_000  # default unit price in cents


@pytest.fixture
def shop():
    """A new store with 5 units of SKU 'A' for every test."""
    return Bookstore({'A': 5})


def snapshot(store):
    """Deep copy of everything an invalid call must not change (R-O6, R-O11)."""
    return copy.deepcopy(store.stock), copy.deepcopy(store.orders)


def assert_rejected(store, error, call, *args, **kwargs):
    """Call must raise `error` and leave stock and orders exactly as they were."""
    before = snapshot(store)
    with pytest.raises(error):
        call(*args, **kwargs)
    assert snapshot(store) == before


def assert_placed(store, order_id, total, stock_after, sku='A'):
    """R-O7: stock decreased, total stored, status PLACED."""
    assert store.stock[sku] == stock_after
    assert store.orders[order_id]['total'] == total
    assert store.orders[order_id]['status'] == 'PLACED'


def status(store, order_id):
    return store.orders[order_id]['status']


# ---------------------------------------------------------------------------
# Boundary value analysis – quantity, unit price, stock (orders_ep_bva.md §4.1–4.3)
# All flags False: no discount, shipping 1,000 below 15,000.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "stock, quantity, unit_price, expected_total, stock_after",
    [
        pytest.param(5, 1, PRICE, 3_000, 4, id="BV-Q3_R-O3_R-O7"),
        pytest.param(5, 4, PRICE, 9_000, 1, id="BV-Q4_R-O5_R-O7"),
        pytest.param(5, 5, PRICE, 11_000, 0, id="BV-Q5_R-O5_R-O7"),
        pytest.param(5, 1, 1, 1_001, 4, id="BV-U3_R-O4_R-O7"),
        pytest.param(1, 1, PRICE, 3_000, 0, id="BV-K2_R-O5_R-O7"),
        pytest.param(2, 1, PRICE, 3_000, 1, id="BV-K3_R-O5_R-O7"),
    ],
)
def test_place_valid_boundaries(stock, quantity, unit_price, expected_total, stock_after):
    store = Bookstore({'A': stock})
    store.place('O1', 'A', quantity, unit_price)
    assert_placed(store, 'O1', expected_total, stock_after)


@pytest.mark.parametrize(
    "stock, quantity, unit_price",
    [
        pytest.param(5, -1, PRICE, id="BV-Q1_R-O3_R-O6"),
        pytest.param(5, 0, PRICE, id="BV-Q2_R-O3_R-O6"),
        pytest.param(5, 6, PRICE, id="BV-Q6_R-O5_R-O6"),
        pytest.param(5, 1, -1, id="BV-U1_R-O4_R-O6"),
        pytest.param(5, 1, 0, id="BV-U2_R-O4_R-O6"),
        pytest.param(5, -1, -1, id="BV-U4_R-O3_R-O4_R-O6"),
        pytest.param(0, 1, PRICE, id="BV-K1_R-O5_R-O6"),
    ],
)
def test_place_invalid_boundaries(stock, quantity, unit_price):
    store = Bookstore({'A': stock})
    assert_rejected(store, ValueError, store.place, 'O1', 'A', quantity, unit_price)


# ---------------------------------------------------------------------------
# Stock limit is the CURRENT stock (orders_ep_bva.md §4.3, BV-K4..K6)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "second_quantity, expected_total, stock_after",
    [
        pytest.param(1, 3_000, 1, id="BV-K4_R-O5_R-O7"),
        pytest.param(2, 5_000, 0, id="BV-K5_R-O5_R-O7"),
    ],
)
def test_second_order_within_remaining_stock(shop, second_quantity, expected_total,
                                             stock_after):
    shop.place('O1', 'A', 3, PRICE)
    shop.place('O2', 'A', second_quantity, PRICE)
    assert_placed(shop, 'O2', expected_total, stock_after)


def test_second_order_above_remaining_stock(shop):
    """BV-K6, R-O5, R-O6: 3 > remaining 2, although 3 <= initial 5."""
    shop.place('O1', 'A', 3, PRICE)
    assert_rejected(shop, ValueError, shop.place, 'O2', 'A', 3, PRICE)
    assert shop.stock['A'] == 2


# ---------------------------------------------------------------------------
# Order ID partitions (orders_ep_bva.md §5.1)
# ---------------------------------------------------------------------------

def test_two_orders_with_different_ids(shop):
    """EP-I1a, R-O1, R-O7"""
    shop.place('O1', 'A', 1, PRICE)
    shop.place('O2', 'A', 1, PRICE)
    assert set(shop.orders) == {'O1', 'O2'}
    assert shop.stock['A'] == 3


def test_duplicate_id_same_data(shop):
    """EP-I0a, R-O1, R-O6"""
    shop.place('O1', 'A', 1, PRICE)
    assert_rejected(shop, ValueError, shop.place, 'O1', 'A', 1, PRICE)
    assert shop.stock['A'] == 4


def test_duplicate_id_different_data_keeps_first_order(shop):
    """EP-I0b, R-O1, R-O6"""
    shop.place('O1', 'A', 1, PRICE)
    assert_rejected(shop, ValueError, shop.place, 'O1', 'A', 2, PRICE)
    assert shop.stock['A'] == 4
    assert_placed(shop, 'O1', 3_000, 4)


def test_duplicate_id_of_cancelled_order(shop):
    """EP-I0c / ST-I9, R-O1, R-O11"""
    shop.place('O1', 'A', 1, PRICE)
    shop.cancel('O1')
    assert_rejected(shop, ValueError, shop.place, 'O1', 'A', 1, PRICE)
    assert shop.stock['A'] == 5
    assert status(shop, 'O1') == 'CANCELLED'


def test_id_of_rejected_order_is_still_free(shop):
    """EP-I1b, R-O6, R-O7"""
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 0, PRICE)
    shop.place('O1', 'A', 1, PRICE)
    assert_placed(shop, 'O1', 3_000, 4)


# ---------------------------------------------------------------------------
# SKU partitions (orders_ep_bva.md §5.2)
# ---------------------------------------------------------------------------

def test_order_changes_only_its_own_sku():
    """EP-A1a, R-O2, R-O7"""
    store = Bookstore({'A': 5, 'B': 3})
    store.place('O1', 'A', 1, PRICE)
    assert store.stock == {'A': 4, 'B': 3}
    assert_placed(store, 'O1', 3_000, 4)


def test_unknown_sku_raises_value_error():
    """EP-A0a, R-O2, R-O6: ValueError, not KeyError; Z is not added."""
    store = Bookstore({'A': 5, 'B': 3})
    assert_rejected(store, ValueError, store.place, 'O1', 'Z', 1, PRICE)
    assert 'Z' not in store.stock


# ---------------------------------------------------------------------------
# Representative values and pricing integration (orders_ep_bva.md §6), stock 10
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "quantity, unit_price, premium, coupon, express, expected_total, stock_after",
    [
        pytest.param(3, PRICE, False, False, False, 7_000, 7, id="EP-4_R-O7"),
        pytest.param(3, PRICE, False, True, True, 7_200, 7, id="EP-5_R-O7"),
        pytest.param(2, 6_000, True, False, False, 10_700, 8, id="EP-6_R-O7"),
        pytest.param(4, 5_000, False, False, False, 20_000, 6, id="EP-7_R-O7"),
        # coupon and express separately: EP-5 alone cannot detect swapped flags
        pytest.param(3, PRICE, False, True, False, 6_700, 7, id="EP-8_R-O7"),
        pytest.param(3, PRICE, False, False, True, 7_500, 7, id="EP-9_R-O7"),
    ],
)
def test_place_representative_valid(quantity, unit_price, premium, coupon, express,
                                    expected_total, stock_after):
    store = Bookstore({'A': 10})
    store.place('O1', 'A', quantity, unit_price, premium=premium, coupon=coupon,
                express=express)
    assert_placed(store, 'O1', expected_total, stock_after)


@pytest.mark.parametrize(
    "quantity, unit_price",
    [
        pytest.param(-5, PRICE, id="EP-1_R-O3_R-O6"),
        pytest.param(50, PRICE, id="EP-2_R-O5_R-O6"),
        pytest.param(3, -500, id="EP-3_R-O4_R-O6"),
    ],
)
def test_place_representative_invalid(quantity, unit_price):
    store = Bookstore({'A': 10})
    assert_rejected(store, ValueError, store.place, 'O1', 'A', quantity, unit_price)


# ---------------------------------------------------------------------------
# State transitions – valid (orders_state_transitions.md §4.1)
# ---------------------------------------------------------------------------

def test_place_enters_placed(shop):
    """ST-V1, R-O7"""
    shop.place('O1', 'A', 2, PRICE)
    assert status(shop, 'O1') == 'PLACED'
    assert shop.stock['A'] == 3


def test_ship_placed_order(shop):
    """ST-V2, R-O8, R-O9: stock does not change."""
    shop.place('O1', 'A', 2, PRICE)
    shop.ship('O1')
    assert status(shop, 'O1') == 'SHIPPED'
    assert shop.stock['A'] == 3


def test_cancel_placed_order_restores_stock(shop):
    """ST-V3, R-O8, R-O10"""
    shop.place('O1', 'A', 2, PRICE)
    shop.cancel('O1')
    assert status(shop, 'O1') == 'CANCELLED'
    assert shop.stock['A'] == 5


# ---------------------------------------------------------------------------
# State transitions – invalid (orders_state_transitions.md §4.2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "event",
    [
        pytest.param('ship', id="ST-I1_R-O12"),
        pytest.param('cancel', id="ST-I2_R-O12"),
    ],
)
def test_unknown_order_id_raises_key_error(shop, event):
    assert_rejected(shop, KeyError, getattr(shop, event), 'X')
    assert shop.stock['A'] == 5


def test_place_again_on_placed_order(shop):
    """ST-I3, R-O1, R-O6"""
    shop.place('O1', 'A', 2, PRICE)
    assert_rejected(shop, ValueError, shop.place, 'O1', 'A', 2, PRICE)
    assert status(shop, 'O1') == 'PLACED'
    assert shop.stock['A'] == 3


@pytest.mark.parametrize(
    "event",
    [
        pytest.param('ship', id="ST-I4_R-O11"),
        pytest.param('cancel', id="ST-I5_R-O8_R-O11"),
    ],
)
def test_shipped_is_terminal(shop, event):
    shop.place('O1', 'A', 2, PRICE)
    shop.ship('O1')
    assert_rejected(shop, ValueError, getattr(shop, event), 'O1')
    assert status(shop, 'O1') == 'SHIPPED'
    assert shop.stock['A'] == 3


def test_place_again_on_shipped_order(shop):
    """ST-I6, R-O1, R-O11"""
    shop.place('O1', 'A', 2, PRICE)
    shop.ship('O1')
    assert_rejected(shop, ValueError, shop.place, 'O1', 'A', 2, PRICE)
    assert status(shop, 'O1') == 'SHIPPED'
    assert shop.stock['A'] == 3


@pytest.mark.parametrize(
    "event",
    [
        pytest.param('ship', id="ST-I7_R-O8_R-O11"),
        pytest.param('cancel', id="ST-I8_R-O10_R-O11"),
    ],
)
def test_cancelled_is_terminal(shop, event):
    shop.place('O1', 'A', 2, PRICE)
    shop.cancel('O1')
    assert_rejected(shop, ValueError, getattr(shop, event), 'O1')
    assert status(shop, 'O1') == 'CANCELLED'
    assert shop.stock['A'] == 5  # restored exactly once, not 7


# ---------------------------------------------------------------------------
# Several orders (orders_state_transitions.md §4.3)
# ---------------------------------------------------------------------------

def test_cancel_restores_only_its_own_quantity(shop):
    """ST-M1, R-O10: 5 - 3 - 1 + 3 = 4, not the initial 5."""
    shop.place('O1', 'A', 3, PRICE)
    shop.place('O2', 'A', 1, PRICE)
    shop.cancel('O1')
    assert shop.stock['A'] == 4
    assert status(shop, 'O1') == 'CANCELLED'
    assert status(shop, 'O2') == 'PLACED'


def test_ship_affects_only_its_own_order(shop):
    """ST-M2, R-O9"""
    shop.place('O1', 'A', 2, PRICE)
    shop.place('O2', 'A', 1, PRICE)
    shop.ship('O1')
    assert shop.stock['A'] == 2
    assert status(shop, 'O1') == 'SHIPPED'
    assert status(shop, 'O2') == 'PLACED'


def test_ship_one_cancel_other(shop):
    """ST-M3, R-O9, R-O10"""
    shop.place('O1', 'A', 2, PRICE)
    shop.place('O2', 'A', 1, PRICE)
    shop.ship('O1')
    shop.cancel('O2')
    assert shop.stock['A'] == 3
    assert status(shop, 'O1') == 'SHIPPED'
    assert status(shop, 'O2') == 'CANCELLED'


def test_rejected_order_is_unknown_for_ship(shop):
    """ST-M4, R-O6, R-O12"""
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 0, PRICE)
    assert_rejected(shop, KeyError, shop.ship, 'O1')
