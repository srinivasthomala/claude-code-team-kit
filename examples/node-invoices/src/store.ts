// In-memory storage. A real service would use a database; the interface stays the same.
import { InvoiceIn, type Invoice, type Status } from "./models.js";
import { totalCents } from "./pricing.js";

/** Allowed status changes. Anything else is rejected. */
export const TRANSITIONS: Record<Status, readonly Status[]> = {
  draft: ["sent", "void"],
  sent: ["paid", "void"],
  paid: [],
  void: [],
};

export class InvalidTransition extends Error {}

export class InvoiceStore {
  private invoices = new Map<number, Invoice>();
  private nextId = 1;

  /** Validates untrusted input with the zod schema, then stores a draft invoice. */
  create(input: unknown): Invoice {
    const data = InvoiceIn.parse(input);
    const invoice: Invoice = {
      ...data,
      id: this.nextId++,
      status: "draft",
      totalCents: totalCents(data.items, data.discountPercent, data.taxRateBps),
    };
    this.invoices.set(invoice.id, invoice);
    return invoice;
  }

  get(id: number): Invoice | undefined {
    return this.invoices.get(id);
  }

  list(status?: Status): Invoice[] {
    return [...this.invoices.values()].filter((i) => status === undefined || i.status === status);
  }

  setStatus(id: number, next: Status): Invoice {
    const invoice = this.invoices.get(id);
    if (!invoice) throw new RangeError(`no invoice ${id}`);
    if (!TRANSITIONS[invoice.status].includes(next)) {
      throw new InvalidTransition(`cannot change ${invoice.status} to ${next}`);
    }
    invoice.status = next;
    return invoice;
  }
}
