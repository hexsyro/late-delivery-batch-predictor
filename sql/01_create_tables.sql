-- Raw tables, primary keys and constraints.
-- Order matters: parent tables first, so foreign keys have something to point to.

CREATE TABLE IF NOT EXISTS customers (
    customer_id                TEXT PRIMARY KEY,
    customer_unique_id         TEXT,
    customer_zip_code_prefix   INTEGER NOT NULL,
    customer_city              TEXT,
    customer_state             TEXT
);

CREATE TABLE IF NOT EXISTS sellers (
    seller_id                TEXT PRIMARY KEY,
    seller_zip_code_prefix   INTEGER NOT NULL,
    seller_city              TEXT,
    seller_state             TEXT
);

CREATE TABLE IF NOT EXISTS products (
    product_id              TEXT PRIMARY KEY,
    product_category_name   TEXT,
    product_photos_qty      INTEGER,
    product_weight_g        NUMERIC,
    product_length_cm       NUMERIC,
    product_height_cm       NUMERIC,
    product_width_cm        NUMERIC
);

CREATE TABLE IF NOT EXISTS product_category_translation (
    product_category_name           TEXT PRIMARY KEY,
    product_category_name_english   TEXT
);

CREATE TABLE IF NOT EXISTS orders (
    order_id                        TEXT PRIMARY KEY,
    customer_id                     TEXT NOT NULL REFERENCES customers (customer_id),
    order_status                    TEXT NOT NULL,
    order_purchase_timestamp        TIMESTAMP NOT NULL,
    order_approved_at               TIMESTAMP,
    order_delivered_carrier_date    TIMESTAMP,
    order_delivered_customer_date   TIMESTAMP,
    order_estimated_delivery_date   TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id              TEXT    NOT NULL REFERENCES orders (order_id),
    order_item_id         INTEGER NOT NULL,
    product_id            TEXT    REFERENCES products (product_id),
    seller_id             TEXT    REFERENCES sellers (seller_id),
    shipping_limit_date   TIMESTAMP,
    price                 NUMERIC,
    freight_value         NUMERIC,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE IF NOT EXISTS order_payments (
    order_id               TEXT    NOT NULL REFERENCES orders (order_id),
    payment_sequential     INTEGER NOT NULL,
    payment_type           TEXT    NOT NULL,
    payment_installments   INTEGER,
    payment_value          NUMERIC,
    PRIMARY KEY (order_id, payment_sequential)
);