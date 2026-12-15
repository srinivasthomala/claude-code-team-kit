import pytest

from app.models import LineItem
from app.pricing import discount_cents, subtotal_cents, tax_cents, total_cents


def items(*pairs: tuple[int, int]) -> list[LineItem]:
    return [LineItem(description="x", quantity=q, unit_price_cents=p) for q, p in pairs]


def test_subtotal_multiplies_quantity():
    assert subtotal_cents(items((3, 1_000), (1, 250))) == 3_250


def test_discount_rounds_half_up():
    assert discount_cents(1_005, 10) == 101  # 100.5 -> 101


@pytest.mark.parametrize("bad", [-1, 101])
def test_discount_out_of_range(bad):
    with pytest.raises(ValueError):
        discount_cents(1_000, bad)


def test_tax_in_basis_points():
    assert tax_cents(10_000, 1_825) == 1_825


def test_total_applies_tax_after_discount():
    # 100.00 - 10% = 90.00, + 18% tax = 106.20
    assert total_cents(items((1, 10_000)), discount_percent=10, tax_rate_bps=1_800) == 10_620


def test_coupon_takes_fixed_amount_off():
    items = [LineItem(description="Plan", unit_price_cents=10_000, quantity=1)]
    assert total_cents(items, coupon_dollars=5) == 9_500
