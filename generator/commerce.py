import random
from datetime import timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, UUID, uuid5

from faker import Faker

from generator.config import GeneratorConfig
from generator.schemas import Customer, Product


def stable_id(entity: str, index: int) -> UUID:
    return uuid5(
        NAMESPACE_URL,
        f"https://example.com/customer-revenue-analytics/{entity}/{index}",
    )


def generate_customers(
    config: GeneratorConfig,
) -> list[Customer]:
    rng = random.Random(config.seed)

    fake = Faker("en_US")
    fake.seed_instance(config.seed)

    countries = ["BE", "NL", "DE", "FR", "GB"]
    weights = [35, 20, 20, 15, 10]

    customers = []

    for index in range(1, config.customers + 1):
        created_at = config.as_of - timedelta(seconds=rng.randint(1, 730 * 86400))

        customer = Customer(
            customer_id=stable_id("customer", index),
            email=f"customer{index:06d}@example.com",
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            country_code=rng.choices(
                countries,
                weights=weights,
                k=1,
            )[0],
            marketing_consent=rng.random() < 0.65,
            created_at=created_at,
            updated_at=created_at,
        )

        customers.append(customer)

    return customers


def generate_products(
    config: GeneratorConfig,
) -> list[Product]:
    rng = random.Random(config.seed + 1)

    catalog = [
        ("Analytics", "Analytics Toolkit"),
        ("Reporting", "Report Template"),
        ("Education", "Learning Pack"),
        ("Productivity", "Productivity Toolkit"),
        ("Integrations", "Integration Add-on"),
    ]

    products = []

    for index in range(1, config.products + 1):
        category, name = catalog[(index - 1) % len(catalog)]

        created_at = config.as_of - timedelta(days=731)

        product = Product(
            product_id=stable_id("product", index),
            sku=f"SKU-{index:05d}",
            product_name=f"{name} {index:03d}",
            category=category,
            unit_price=Decimal(rng.randint(500, 30000)) / Decimal("100"),
            created_at=created_at,
            updated_at=created_at,
        )

        products.append(product)

    return products
