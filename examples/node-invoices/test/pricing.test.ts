import { describe, expect, it } from "vitest";

import type { LineItem } from "../src/models.js";
import { discountCents, subtotalCents, taxCents, totalCents } from "../src/pricing.js";

const items = (...pairs: [number, number][]): LineItem[] =>
  pairs.map(([quantity, unitPriceCents]) => ({ description: "x", quantity, unitPriceCents }));

describe("pricing", () => {
  it("multiplies quantity in the subtotal", () => {
    expect(subtotalCents(items([3, 1_000], [1, 250]))).toBe(3_250);
  });

  it("rounds the discount half up", () => {
    expect(discountCents(1_005, 10)).toBe(101); // 100.5 -> 101
    expect(discountCents(1_004, 10)).toBe(100); // 100.4 -> 100
  });

  it.each([-1, 101, 2.5])("rejects discount %s", (bad) => {
    expect(() => discountCents(1_000, bad)).toThrow(RangeError);
  });

  it("reads tax in basis points", () => {
    expect(taxCents(10_000, 1_825)).toBe(1_825);
  });

  it("applies tax after the discount", () => {
    // 100.00 - 10% = 90.00, + 18% tax = 106.20
    expect(totalCents(items([1, 10_000]), 10, 1_800)).toBe(10_620);
  });
});
