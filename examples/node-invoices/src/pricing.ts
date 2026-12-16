// Invoice math. All money is integer cents; never use floating-point division for money.
import type { LineItem } from "./models.js";

/** Integer division rounded half up, for non-negative values. Exact: no floats involved. */
function divideHalfUp(numerator: number, denominator: number): number {
  return Math.floor((2 * numerator + denominator) / (2 * denominator));
}

export function subtotalCents(items: LineItem[]): number {
  return items.reduce((sum, item) => sum + item.unitPriceCents * item.quantity, 0);
}

/** Discount for a whole-number percent (0-100), rounded half up to the cent. */
export function discountCents(subtotal: number, discountPercent: number): number {
  if (!Number.isInteger(discountPercent) || discountPercent < 0 || discountPercent > 100) {
    throw new RangeError("discountPercent must be a whole number between 0 and 100");
  }
  return divideHalfUp(subtotal * discountPercent, 100);
}

/** Tax on the amount after discount. Rate in basis points (1825 = 18.25%). */
export function taxCents(taxable: number, taxRateBps: number): number {
  if (!Number.isInteger(taxRateBps) || taxRateBps < 0) {
    throw new RangeError("taxRateBps must be a non-negative whole number");
  }
  return divideHalfUp(taxable * taxRateBps, 10_000);
}

export function totalCents(items: LineItem[], discountPercent = 0, taxRateBps = 0): number {
  const sub = subtotalCents(items);
  const afterDiscount = sub - discountCents(sub, discountPercent);
  return afterDiscount + taxCents(afterDiscount, taxRateBps);
}
