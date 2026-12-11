BEGIN;

-- Customers
CREATE TABLE customers (
    customer_id UUID PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    country_code CHAR(2) NOT NULL,
    marketing_consent BOOLEAN NOT NULL DEFAULT FALSE,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,

    CHECK (updated_at >= created_at)
);

-- Product catalog
CREATE TABLE products (
    product_id UUID PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'EUR',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,

    CHECK (unit_price >= 0),
    CHECK (currency = 'EUR'),
    CHECK (updated_at >= created_at)
);

-- Orders
CREATE TABLE orders (
    order_id UUID PRIMARY KEY,

    customer_id UUID NOT NULL
        REFERENCES customers(customer_id),

    order_status TEXT NOT NULL,
    ordered_at TIMESTAMPTZ NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'EUR',

    subtotal_amount NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    tax_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    total_amount NUMERIC(12, 2) NOT NULL,

    updated_at TIMESTAMPTZ NOT NULL,

    CHECK (
        order_status IN (
            'pending',
            'completed',
            'cancelled'
        )
    ),

    CHECK (currency = 'EUR'),
    CHECK (subtotal_amount >= 0),
    CHECK (discount_amount >= 0),
    CHECK (discount_amount <= subtotal_amount),
    CHECK (tax_amount >= 0),
    CHECK (shipping_amount >= 0),

    CONSTRAINT order_total_reconciles CHECK (
        total_amount =
            subtotal_amount
            - discount_amount
            + tax_amount
            + shipping_amount
    ),

    CHECK (updated_at >= ordered_at)
);

-- Individual order lines
CREATE TABLE order_items (
    order_item_id UUID PRIMARY KEY,

    order_id UUID NOT NULL
        REFERENCES orders(order_id),

    product_id UUID NOT NULL
        REFERENCES products(product_id),

    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    line_total_amount NUMERIC(12, 2) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,

    CHECK (quantity > 0),
    CHECK (unit_price >= 0),
    CHECK (discount_amount >= 0),
    CHECK (discount_amount <= quantity * unit_price),

    CONSTRAINT order_line_total_reconciles CHECK (
        line_total_amount =
            quantity * unit_price - discount_amount
    )
);

-- Index foreign keys for common lookups
CREATE INDEX idx_orders_customer_id
    ON orders(customer_id);

CREATE INDEX idx_order_items_order_id
    ON order_items(order_id);

CREATE INDEX idx_order_items_product_id
    ON order_items(product_id);

COMMIT;