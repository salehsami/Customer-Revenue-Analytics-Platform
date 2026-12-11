from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field


class Customer(BaseModel):
    customer_id: UUID
    email: str
    first_name: str
    last_name: str

    country_code: str = Field(
        min_length=2,
        max_length=2,
    )

    marketing_consent: bool
    is_deleted: bool = False

    created_at: AwareDatetime
    updated_at: AwareDatetime


class Product(BaseModel):
    product_id: UUID
    sku: str
    product_name: str
    category: str

    unit_price: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2,
    )

    currency: Literal["EUR"] = "EUR"
    is_active: bool = True

    created_at: AwareDatetime
    updated_at: AwareDatetime
