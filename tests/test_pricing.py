"""Tests for bookstore/pricing.py derived from the Phase A designs.

Expected values come from the specification (section 4 of the project brief), not from the
implementation. Each test id names the design row it implements and the requirement(s) it
checks, so `pytest -v` output doubles as the traceability record:

    BV-xx / EP-x  -> docs/test_design/pricing_ep_bva.md
    DCx / SCx     -> docs/test_design/pricing_decision_tables.md (complete rules)
    DRx / SRx     -> docs/test_design/pricing_decision_tables.md (reduced rules)
    R-P1 .. R-P7  -> requirement IDs defined in pricing_ep_bva.md

The pricing functions are pure (no shared state), so no fixtures are needed: every test
calls the function with fresh arguments.
"""

import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee

FLAG_PAIRS = [(False, False), (False, True), (True, False), (True, True)]


# ---------------------------------------------------------------------------
# Boundary value analysis – discount_rate (pricing_ep_bva.md §4.1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected",
    [
        pytest.param(0, False, False, 0, id="BV-D2_R-P1_R-P3"),
        pytest.param(1, True, False, 10, id="BV-D3_R-P2"),
        pytest.param(9_999, True, False, 10, id="BV-D4_R-P2"),
        pytest.param(10_000, True, False, 15, id="BV-D5_R-P2"),
        pytest.param(10_001, True, False, 15, id="BV-D6_R-P2"),
        pytest.param(10_000, False, True, 5, id="BV-D7_R-P3"),
        pytest.param(10_000, True, True, 15, id="BV-D8_R-P3"),
    ],
)
def test_discount_rate_boundaries(subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected


def test_discount_rate_rejects_last_negative_value():
    """BV-D1, R-P1: -1 is the largest invalid subtotal."""
    with pytest.raises(ValueError):
        discount_rate(-1, False, False)


# ---------------------------------------------------------------------------
# Boundary value analysis – shipping_fee (pricing_ep_bva.md §4.2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "subtotal, premium, express, expected",
    [
        pytest.param(0, False, False, 1_000, id="BV-S2_R-P1_R-P5"),
        pytest.param(14_999, False, False, 1_000, id="BV-S3_R-P5"),
        pytest.param(15_000, False, False, 0, id="BV-S4_R-P4"),
        pytest.param(15_001, False, False, 0, id="BV-S5_R-P4"),
        pytest.param(14_999, True, False, 500, id="BV-S6_R-P5"),
        pytest.param(15_000, True, False, 0, id="BV-S7_R-P4"),
        pytest.param(14_999, False, True, 1_500, id="BV-S8_R-P5"),
        pytest.param(15_000, False, True, 0, id="BV-S9_R-P4"),
    ],
)
def test_shipping_fee_boundaries(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


def test_shipping_fee_rejects_last_negative_value():
    """BV-S1, R-P1: -1 is the largest invalid subtotal."""
    with pytest.raises(ValueError):
        shipping_fee(-1, False, False)


# ---------------------------------------------------------------------------
# Boundary value analysis – order_total (pricing_ep_bva.md §4.3)
# total = subtotal - floor(subtotal * rate / 100) + shipping(original subtotal)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "subtotal, premium, coupon, express, expected",
    [
        pytest.param(0, False, False, False, 1_000, id="BV-T2_R-P1_R-P6"),
        pytest.param(0, True, False, False, 500, id="BV-T3_R-P1_R-P6"),
        pytest.param(9_999, True, False, False, 9_500, id="BV-T4_R-P6_round-down"),
        pytest.param(10_000, True, False, False, 9_000, id="BV-T5_R-P2_R-P6"),
        pytest.param(10_001, True, False, False, 9_001, id="BV-T6_R-P6_round-down"),
        pytest.param(14_999, False, True, True, 15_750, id="BV-T7_R-P5_R-P6"),
        pytest.param(15_000, False, True, False, 14_250, id="BV-T8_R-P4_R-P7"),
        pytest.param(15_000, True, False, False, 12_750, id="BV-T9_R-P4_R-P7"),
        pytest.param(19, False, True, False, 1_019, id="BV-T10_R-P6_sub-cent"),
    ],
)
def test_order_total_boundaries(subtotal, premium, coupon, express, expected):
    assert order_total(subtotal, premium, coupon, express) == expected


def test_order_total_rejects_last_negative_value():
    """BV-T1 / rule TN, R-P1."""
    with pytest.raises(ValueError):
        order_total(-1, False, False, False)


# ---------------------------------------------------------------------------
# Equivalence partitions – representative values (pricing_ep_bva.md §4.4)
# ---------------------------------------------------------------------------

def test_discount_rate_rejects_representative_negative():
    """EP-1 (EP-S0), R-P1."""
    with pytest.raises(ValueError):
        discount_rate(-5_000, True, True)


def test_shipping_fee_rejects_representative_negative():
    """EP-2 (EP-S0), R-P1."""
    with pytest.raises(ValueError):
        shipping_fee(-5_000, True, True)


@pytest.mark.parametrize(
    "func, args, expected",
    [
        pytest.param(discount_rate, (5_000, True, False), 10, id="EP-3_S1_R-P2"),
        pytest.param(discount_rate, (12_000, True, False), 15, id="EP-4_S2_R-P2"),
        pytest.param(shipping_fee, (12_000, False, False), 1_000, id="EP-5_S2_R-P5"),
        pytest.param(shipping_fee, (20_000, True, True), 0, id="EP-6_S3_R-P4"),
        pytest.param(order_total, (20_000, False, False, False), 20_000, id="EP-7_S3_R-P6"),
    ],
)
def test_representative_partition_values(func, args, expected):
    assert func(*args) == expected


# ---------------------------------------------------------------------------
# Decision table – discount (pricing_decision_tables.md §1)
# C1 = subtotal >= 10,000 realised as 10,000 (T) / 9,999 (F)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected",
    [
        pytest.param(10_000, True, True, 15, id="DC1/DR1_R-P2_R-P3"),
        pytest.param(10_000, True, False, 15, id="DC2/DR1_R-P2"),
        pytest.param(10_000, False, True, 5, id="DC3/DR3_R-P3"),
        pytest.param(10_000, False, False, 0, id="DC4/DR4_R-P3"),
        pytest.param(9_999, True, True, 10, id="DC5/DR2_R-P2_R-P3"),
        pytest.param(9_999, True, False, 10, id="DC6/DR2_R-P2"),
        pytest.param(9_999, False, True, 5, id="DC7/DR3_R-P3"),
        pytest.param(9_999, False, False, 0, id="DC8/DR4_R-P3"),
    ],
)
def test_discount_decision_table(subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected


@pytest.mark.parametrize("premium, coupon", FLAG_PAIRS)
def test_discount_negative_subtotal_ignores_flags(premium, coupon):
    """Rule DN, R-P1: ValueError for every flag combination."""
    with pytest.raises(ValueError):
        discount_rate(-1, premium, coupon)


# ---------------------------------------------------------------------------
# Decision table – shipping (pricing_decision_tables.md §2)
# C1 = subtotal >= 15,000 realised as 15,000 (T) / 14,999 (F)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "subtotal, premium, express, expected",
    [
        pytest.param(15_000, True, True, 0, id="SC1/SR1_R-P4"),
        pytest.param(15_000, True, False, 0, id="SC2/SR1_R-P4"),
        pytest.param(15_000, False, True, 0, id="SC3/SR1_R-P4"),
        pytest.param(15_000, False, False, 0, id="SC4/SR1_R-P4"),
        pytest.param(14_999, True, True, 500, id="SC5/SR2_R-P5"),
        pytest.param(14_999, True, False, 500, id="SC6/SR2_R-P5"),
        pytest.param(14_999, False, True, 1_500, id="SC7/SR3_R-P5"),
        pytest.param(14_999, False, False, 1_000, id="SC8/SR4_R-P5"),
    ],
)
def test_shipping_decision_table(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


@pytest.mark.parametrize("premium, express", FLAG_PAIRS)
def test_shipping_negative_subtotal_ignores_flags(premium, express):
    """Rule SN, R-P1: ValueError for every flag combination."""
    with pytest.raises(ValueError):
        shipping_fee(-1, premium, express)
