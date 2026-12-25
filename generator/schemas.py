from decimal import Decimal
from typing import Annotated, Literal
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


Money = Annotated[
    Decimal,
    Field(ge=0, max_digits=12, decimal_places=2),
]


class Order(BaseModel):
    order_id: UUID
    customer_id: UUID

    order_status: Literal[
        "pending",
        "completed",
        "cancelled",
    ]

    ordered_at: AwareDatetime
    currency: Literal["EUR"] = "EUR"

    subtotal_amount: Money
    discount_amount: Money
    tax_amount: Money
    shipping_amount: Money
    total_amount: Money

    updated_at: AwareDatetime


class OrderItem(BaseModel):
    order_item_id: UUID
    order_id: UUID
    product_id: UUID

    quantity: int = Field(gt=0)

    unit_price: Money
    discount_amount: Money
    line_total_amount: Money

    updated_at: AwareDatetime
