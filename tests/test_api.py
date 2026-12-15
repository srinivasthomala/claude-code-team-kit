from fastapi.testclient import TestClient

from app.main import app, store

client = TestClient(app)

INVOICE = {
    "customer": "Acme",
    "items": [{"description": "Setup", "quantity": 2, "unit_price_cents": 5_000}],
    "discount_percent": 0,
    "tax_rate_bps": 1_000,
    "due": "2027-01-31",
}


def setup_function():
    store.__init__()


def test_create_and_get():
    created = client.post("/invoices", json=INVOICE).json()
    assert created["total_cents"] == 11_000
    assert client.get(f"/invoices/{created['id']}").json() == created


def test_unknown_invoice_is_404():
    assert client.get("/invoices/999").status_code == 404


def test_status_flow():
    inv = client.post("/invoices", json=INVOICE).json()
    assert client.post(f"/invoices/{inv['id']}/status/sent").status_code == 200
    assert client.post(f"/invoices/{inv['id']}/status/paid").json()["status"] == "paid"


def test_paid_invoice_cannot_be_voided():
    inv = client.post("/invoices", json=INVOICE).json()
    client.post(f"/invoices/{inv['id']}/status/sent")
    client.post(f"/invoices/{inv['id']}/status/paid")
    assert client.post(f"/invoices/{inv['id']}/status/void").status_code == 409


def test_rejects_empty_items():
    assert client.post("/invoices", json={**INVOICE, "items": []}).status_code == 422
