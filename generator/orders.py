import random
from collections import Counter
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid5

from generator.commerce import stable_id
from generator.config import GeneratorConfig
from generator.schemas import Customer, Order, OrderItem, Product


CENT = Decimal("0.01")
TAX_RATE = Decimal("0.20")


def money(value: Decimal) -> Decimal:
    return value.quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )


def generate_orders(
    config: GeneratorConfig,
    customers: list[Customer],
    products: list[Product],
) -> tuple[list[Order], list[OrderItem]]:

    if config.orders == 0:
        return [], []

    rng = random.Random(config.seed + 2)

    # Select eligible customers and products.
    eligible = sorted(
        (
            c for c in customers
            if not c.is_deleted
            and c.created_at <= config.as_of
        ),
        key=lambda c: c.customer_id,
    )

    catalog = sorted(
        (
            p for p in products
            if p.is_active
            and p.created_at <= config.as_of
        ),
        key=lambda p: p.sku,
    )

    if not eligible or not catalog:
        raise ValueError(
            "Order generation requires eligible customers and products"
        )

    # Give customers different purchasing tendencies.
    buyer_count = max(1, int(len(eligible) * 0.8))

    buyers = rng.sample(
        eligible,
        k=buyer_count,
    )

    buyer_weights = [
        rng.lognormvariate(0, 1)
        for _ in buyers
    ]

    selected = rng.choices(
        buyers,
        weights=buyer_weights,
        k=config.orders,
    )

    product_by_id = {
        p.product_id: p
        for p in catalog
    }

    orders = []
    items = []

    for index, customer in enumerate(selected, start=1):

        # Generate the order's historical timestamp.
        age_seconds = int(
            (config.as_of - customer.created_at).total_seconds()
        )

        ordered_at = customer.created_at + timedelta(
            seconds=rng.randint(0, age_seconds)
        )

        order_id = stable_id("order", index)

        # Only select products that existed at order time.
        available = [
            p for p in catalog
            if p.created_at <= ordered_at
        ]

        if not available:
            raise ValueError(
                f"No product available at {ordered_at.isoformat()}"
            )

        popularity = [
            (rank + 1) ** -0.8
            for rank in range(len(available))
        ]

        # Select the number of purchased units.
        units = rng.choices(
            [1, 2, 3, 4, 5],
            weights=[30, 35, 20, 10, 5],
            k=1,
        )[0]

        basket = rng.choices(
            available,
            weights=popularity,
            k=units,
        )

        quantities = Counter(
            p.product_id for p in basket
        )

        # Choose a promotional discount.
        discount_pct = rng.choices(
            [0, 5, 10, 20],
            weights=[65, 10, 20, 5],
            k=1,
        )[0]

        discount_rate = (
            Decimal(discount_pct) / Decimal("100")
        )

        lines = []

        # Convert the basket into individual order lines.
        for product_id, quantity in quantities.items():
            product = product_by_id[product_id]

            gross = money(
                product.unit_price * quantity
            )

            discount = money(
                gross * discount_rate
            )

            lines.append(
                OrderItem(
                    order_item_id=uuid5(
                        order_id,
                        str(product_id),
                    ),
                    order_id=order_id,
                    product_id=product_id,
                    quantity=quantity,
                    unit_price=product.unit_price,
                    discount_amount=discount,
                    line_total_amount=gross - discount,
                    updated_at=ordered_at,
                )
            )

        # Calculate the order header from its lines.
        subtotal = sum(
            (
                line.unit_price * line.quantity
                for line in lines
            ),
            Decimal("0.00"),
        )

        discount = sum(
            (
                line.discount_amount
                for line in lines
            ),
            Decimal("0.00"),
        )

        tax = money(
            (subtotal - discount) * TAX_RATE
        )

        shipping = Decimal("0.00")

        # Only recent orders may remain pending.
        if ordered_at >= config.as_of - timedelta(days=7):
            status = rng.choices(
                ["completed", "pending", "cancelled"],
                weights=[75, 20, 5],
                k=1,
            )[0]
        else:
            status = rng.choices(
                ["completed", "cancelled"],
                weights=[92, 8],
                k=1,
            )[0]

        remaining_seconds = int(
            (config.as_of - ordered_at).total_seconds()
        )

        delay = (
            0
            if status == "pending"
            else rng.randint(
                0,
                min(remaining_seconds, 2 * 86400),
            )
        )

        updated_at = ordered_at + timedelta(
            seconds=delay
        )

        orders.append(
            Order(
                order_id=order_id,
                customer_id=customer.customer_id,
                order_status=status,
                ordered_at=ordered_at,
                subtotal_amount=subtotal,
                discount_amount=discount,
                tax_amount=tax,
                shipping_amount=shipping,
                total_amount=(
                    subtotal - discount + tax + shipping
                ),
                updated_at=updated_at,
            )
        )

        items.extend(lines)

    return orders, items