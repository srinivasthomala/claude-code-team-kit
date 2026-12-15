"""In-memory storage. A real service would use a database; the interface stays the same."""

from app.models import Invoice, InvoiceIn, Status
from app.pricing import total_cents

# Allowed status changes. Anything else is rejected.
TRANSITIONS: dict[Status, set[Status]] = {
    Status.draft: {Status.sent, Status.void},
    Status.sent: {Status.paid, Status.void},
    Status.paid: set(),
    Status.void: set(),
}


class InvalidTransition(Exception):
    pass


class InvoiceStore:
    def __init__(self) -> None:
        self._invoices: dict[int, Invoice] = {}
        self._next_id = 1

    def create(self, data: InvoiceIn) -> Invoice:
        invoice = Invoice(
            id=self._next_id,
            total_cents=total_cents(data.items, data.discount_percent, data.tax_rate_bps),
            **data.model_dump(),
        )
        self._invoices[invoice.id] = invoice
        self._next_id += 1
        return invoice

    def get(self, invoice_id: int) -> Invoice | None:
        return self._invoices.get(invoice_id)

    def list(self, status: Status | None = None) -> list[Invoice]:
        return [i for i in self._invoices.values() if status is None or i.status == status]

    def set_status(self, invoice_id: int, new_status: Status) -> Invoice:
        invoice = self._invoices[invoice_id]
        if new_status not in TRANSITIONS[invoice.status]:
            raise InvalidTransition(f"cannot change {invoice.status.value} to {new_status.value}")
        invoice.status = new_status
        return invoice
