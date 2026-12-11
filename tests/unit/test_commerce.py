from decimal import Decimal

from generator.commerce import (
    generate_customers,
    generate_products,
    stable_id,
)
from generator.config import GeneratorConfig


def test_stable_ids():
    assert stable_id("customer", 1) == stable_id("customer", 1)

    assert stable_id("customer", 1) != stable_id("customer", 2)

    assert stable_id("customer", 1) != stable_id("product", 1)


def test_deterministic_generation():
    config = GeneratorConfig(
        customers=20,
        products=10,
    )

    assert generate_customers(config) == generate_customers(config)
    assert generate_products(config) == generate_products(config)


def test_customer_count_and_uniqueness():
    config = GeneratorConfig(customers=100)

    customers = generate_customers(config)

    assert len(customers) == 100

    ids = {c.customer_id for c in customers}
    emails = {c.email for c in customers}

    assert len(ids) == 100
    assert len(emails) == 100


def test_customer_timestamps():
    config = GeneratorConfig(customers=100)

    for customer in generate_customers(config):
        assert customer.created_at <= config.as_of
        assert customer.updated_at == customer.created_at


def test_product_count_and_uniqueness():
    config = GeneratorConfig(products=50)

    products = generate_products(config)

    assert len(products) == 50
    assert len({p.product_id for p in products}) == 50
    assert len({p.sku for p in products}) == 50


def test_product_prices():
    config = GeneratorConfig(products=50)

    for product in generate_products(config):
        assert isinstance(product.unit_price, Decimal)
        assert Decimal("5") <= product.unit_price <= Decimal("300")
        assert product.currency == "EUR"
