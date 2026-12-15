from fastapi import FastAPI, HTTPException

from app.models import Invoice, InvoiceIn, Status
from app.store import InvalidTransition, InvoiceStore

app = FastAPI(title="Invoices sample service")
store = InvoiceStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoices", status_code=201)
def create_invoice(data: InvoiceIn) -> Invoice:
    return store.create(data)


@app.get("/invoices")
def list_invoices(status: Status | None = None) -> list[Invoice]:
    return store.list(status)


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int) -> Invoice:
    invoice = store.get(invoice_id)
    if invoice is None:
        raise HTTPException(404, "invoice not found")
    return invoice


@app.post("/invoices/{invoice_id}/status/{new_status}")
def change_status(invoice_id: int, new_status: Status) -> Invoice:
    if store.get(invoice_id) is None:
        raise HTTPException(404, "invoice not found")
    try:
        return store.set_status(invoice_id, new_status)
    except InvalidTransition as e:
        raise HTTPException(409, str(e)) from e
