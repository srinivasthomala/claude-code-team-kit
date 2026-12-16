import { beforeEach, describe, expect, it } from "vitest";
import { ZodError } from "zod";

import { InvalidTransition, InvoiceStore } from "../src/store.js";

const draft = {
  customer: "Acme",
  items: [{ description: "Plan", quantity: 2, unitPriceCents: 5_000 }],
  discountPercent: 10,
  taxRateBps: 1_800,
  due: "2027-01-31",
};

describe("InvoiceStore", () => {
  let store: InvoiceStore;
  beforeEach(() => {
    store = new InvoiceStore();
  });

  it("creates a draft with the computed total", () => {
    const invoice = store.create(draft);
    expect(invoice).toMatchObject({ id: 1, status: "draft", totalCents: 10_620 });
  });

  it("rejects invalid input", () => {
    expect(() => store.create({ ...draft, items: [] })).toThrow(ZodError);
    expect(() => store.create({ ...draft, due: "soon" })).toThrow(ZodError);
  });

  it("follows the allowed status changes", () => {
    const { id } = store.create(draft);
    store.setStatus(id, "sent");
    expect(store.setStatus(id, "paid").status).toBe("paid");
    expect(store.list("paid")).toHaveLength(1);
  });

  it("treats paid and void as final", () => {
    const { id } = store.create(draft);
    store.setStatus(id, "void");
    expect(() => store.setStatus(id, "sent")).toThrow(InvalidTransition);
  });
});
