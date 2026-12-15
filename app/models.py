from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field


class Status(StrEnum):
    draft = "draft"
    sent = "sent"
    paid = "paid"
    void = "void"


class LineItem(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    quantity: int = Field(gt=0, le=10_000)
    unit_price_cents: int = Field(ge=0)


class InvoiceIn(BaseModel):
    customer: str = Field(min_length=1, max_length=120)
    items: list[LineItem] = Field(min_length=1, max_length=100)
    discount_percent: int = Field(default=0, ge=0, le=100)
    tax_rate_bps: int = Field(default=0, ge=0, le=10_000)
    due: date


class Invoice(InvoiceIn):
    id: int
    status: Status = Status.draft
    total_cents: int
