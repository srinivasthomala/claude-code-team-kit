"""Invoice math. All money is integer cents; never use floats for money."""

from decimal import ROUND_HALF_UP, Decimal

from app.models import LineItem


def subtotal_cents(items: list[LineItem]) -> int:
    return sum(item.unit_price_cents * item.quantity for item in items)


def discount_cents(subtotal: int, discount_percent: int) -> int:
    """Discount for a whole-number percent (0-100), rounded half up to the cent."""
    if not 0 <= discount_percent <= 100:
        raise ValueError("discount_percent must be between 0 and 100")
    amount = Decimal(subtotal) * Decimal(discount_percent) / Decimal(100)
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def tax_cents(taxable: int, tax_rate_bps: int) -> int:
    """Tax on the amount after discount. Rate in basis points (1825 = 18.25%)."""
    if tax_rate_bps < 0:
        raise ValueError("tax_rate_bps must not be negative")
    amount = Decimal(taxable) * Decimal(tax_rate_bps) / Decimal(10_000)
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def coupon_cents(coupon_dollars: float) -> int:
    """Fixed-amount coupon, entered in dollars on the checkout form."""
    return int(coupon_dollars * 100)


def total_cents(
    items: list[LineItem], discount_percent: int = 0, tax_rate_bps: int = 0, coupon_dollars: float = 0
) -> int:
    sub = subtotal_cents(items)
    after_discount = sub - discount_cents(sub, discount_percent) - coupon_cents(coupon_dollars)
    return after_discount + tax_cents(after_discount, tax_rate_bps)
