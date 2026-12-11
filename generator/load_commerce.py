import os

import psycopg

from generator.commerce import (
    generate_customers,
    generate_products,
)
from generator.config import GeneratorConfig

CUSTOMER_INSERT = """
INSERT INTO customers (
    customer_id,
    email,
    first_name,
    last_name,
    country_code,
    marketing_consent,
    is_deleted,
    created_at,
    updated_at
)
VALUES (
    %(customer_id)s,
    %(email)s,
    %(first_name)s,
    %(last_name)s,
    %(country_code)s,
    %(marketing_consent)s,
    %(is_deleted)s,
    %(created_at)s,
    %(updated_at)s
)
ON CONFLICT (customer_id) DO NOTHING;
"""


PRODUCT_INSERT = """
INSERT INTO products (
    product_id,
    sku,
    product_name,
    category,
    unit_price,
    currency,
    is_active,
    created_at,
    updated_at
)
VALUES (
    %(product_id)s,
    %(sku)s,
    %(product_name)s,
    %(category)s,
    %(unit_price)s,
    %(currency)s,
    %(is_active)s,
    %(created_at)s,
    %(updated_at)s
)
ON CONFLICT (product_id) DO NOTHING;
"""


def connect_commerce():
    return psycopg.connect(
        host=os.environ["COMMERCE_DB_HOST"],
        port=int(os.environ["COMMERCE_DB_HOST_PORT"]),
        dbname=os.environ["COMMERCE_DB_NAME"],
        user=os.environ["COMMERCE_DB_USER"],
        password=os.environ["COMMERCE_DB_PASSWORD"],
        connect_timeout=5,
    )


def main():
    config = GeneratorConfig.from_env()

    customers = generate_customers(config)
    products = generate_products(config)

    print(f"Generated customers: {len(customers):,}")
    print(f"Generated products: {len(products):,}")

    with connect_commerce() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(
                CUSTOMER_INSERT,
                [customer.model_dump() for customer in customers],
            )

            inserted_customers = cursor.rowcount

            cursor.executemany(
                PRODUCT_INSERT,
                [product.model_dump() for product in products],
            )

            inserted_products = cursor.rowcount

    print(f"Inserted customers: {inserted_customers:,}")
    print(f"Inserted products: {inserted_products:,}")
    print("Commerce seed completed successfully.")


if __name__ == "__main__":
    main()
