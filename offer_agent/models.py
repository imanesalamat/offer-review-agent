from typing import List, Optional

from pydantic import BaseModel, Field


class OfferLine(BaseModel):
    description: str = Field(description="Line item text exactly as written by the supplier")
    unit: str = Field(description="Unit as written: m2, m, ud, kg...")
    quantity: float
    unit_price: float = Field(description="Price per unit, without VAT")
    line_total: float = Field(description="Line amount as written on the offer")


class Offer(BaseModel):
    supplier: str
    offer_number: Optional[str] = None
    date: Optional[str] = None
    currency: str = "EUR"
    payment_terms: Optional[str] = None
    lines: List[OfferLine]
