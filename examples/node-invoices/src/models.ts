import { z } from "zod";

export const Status = z.enum(["draft", "sent", "paid", "void"]);
export type Status = z.infer<typeof Status>;

export const LineItem = z.object({
  description: z.string().min(1).max(200),
  quantity: z.number().int().positive().max(10_000),
  unitPriceCents: z.number().int().nonnegative(),
});
export type LineItem = z.infer<typeof LineItem>;

export const InvoiceIn = z.object({
  customer: z.string().min(1).max(120),
  items: z.array(LineItem).min(1).max(100),
  discountPercent: z.number().int().min(0).max(100).default(0),
  taxRateBps: z.number().int().min(0).max(10_000).default(0),
  due: z.iso.date(),
});
export type InvoiceIn = z.infer<typeof InvoiceIn>;

export interface Invoice extends InvoiceIn {
  id: number;
  status: Status;
  totalCents: number;
}
