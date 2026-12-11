BEGIN;

INSERT INTO customers (
    customer_id,
    email,
    first_name,
    last_name,
    country_code,
    created_at,
    updated_at
)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'test@example.com',
    'Alex',
    'Test',
    'BE',
    '2026-01-01T00:00:00Z',
    '2026-01-01T00:00:00Z'
);

INSERT INTO products (
    product_id,
    sku,
    product_name,
    category,
    unit_price,
    created_at,
    updated_at
)
VALUES (
    '00000000-0000-0000-0000-000000000011',
    'SKU-001',
    'Test Product',
    'Accessories',
    50.00,
    '2026-01-01T00:00:00Z',
    '2026-01-01T00:00:00Z'
);

INSERT INTO orders (
    order_id,
    customer_id,
    order_status,
    ordered_at,
    subtotal_amount,
    discount_amount,
    tax_amount,
    shipping_amount,
    total_amount,
    updated_at
)
VALUES (
    '00000000-0000-0000-0000-000000000021',
    '00000000-0000-0000-0000-000000000001',
    'completed',
    '2026-02-01T00:00:00Z',
    100.00,
    10.00,
    18.00,
    5.00,
    113.00,
    '2026-02-01T00:00:00Z'
);

INSERT INTO order_items (
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    discount_amount,
    line_total_amount,
    updated_at
)
VALUES (
    '00000000-0000-0000-0000-000000000031',
    '00000000-0000-0000-0000-000000000021',
    '00000000-0000-0000-0000-000000000011',
    2,
    50.00,
    10.00,
    90.00,
    '2026-02-01T00:00:00Z'
);

DO $$
BEGIN
    RAISE NOTICE 'PASS: Valid records inserted';

    -- Test incorrect order total
    BEGIN
        UPDATE orders
        SET total_amount = 999.00
        WHERE order_id =
            '00000000-0000-0000-0000-000000000021';

        RAISE EXCEPTION 'FAIL: Invalid total accepted';

    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'PASS: Invalid total rejected';
    END;

    -- Test invalid customer reference
    BEGIN
        UPDATE orders
        SET customer_id =
            '00000000-0000-0000-0000-000000000999'
        WHERE order_id =
            '00000000-0000-0000-0000-000000000021';

        RAISE EXCEPTION 'FAIL: Invalid customer accepted';

    EXCEPTION
        WHEN foreign_key_violation THEN
            RAISE NOTICE 'PASS: Invalid customer rejected';
    END;

    -- Test invalid order item quantity
    BEGIN
        UPDATE order_items
        SET quantity = 0
        WHERE order_item_id =
            '00000000-0000-0000-0000-000000000031';

        RAISE EXCEPTION 'FAIL: Invalid quantity accepted';

    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'PASS: Invalid quantity rejected';
    END;
END $$;

ROLLBACK;