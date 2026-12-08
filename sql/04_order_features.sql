-- One row per order: model features (no label, nothing known only after purchase).

CREATE OR REPLACE VIEW order_features AS
WITH items AS (
    SELECT oi.order_id,
           COUNT(*)                     AS n_items,
           COUNT(DISTINCT oi.seller_id) AS n_sellers,
           SUM(oi.price)                AS total_price,
           SUM(oi.freight_value)        AS total_freight,
           SUM(p.product_weight_g)      AS total_weight_g
    FROM order_items oi
    LEFT JOIN products p ON p.product_id = oi.product_id
    GROUP BY oi.order_id
),
first_item AS (
    SELECT DISTINCT ON (oi.order_id)
           oi.order_id,
           s.seller_state,
           COALESCE(t.product_category_name_english,
                    p.product_category_name) AS main_category
    FROM order_items oi
    LEFT JOIN sellers s  ON s.seller_id  = oi.seller_id
    LEFT JOIN products p ON p.product_id = oi.product_id
    LEFT JOIN product_category_translation t
           ON t.product_category_name = p.product_category_name
    ORDER BY oi.order_id, oi.order_item_id
),
payments AS (
    SELECT order_id,
           (ARRAY_AGG(payment_type ORDER BY payment_sequential))[1] AS first_payment_type,
           MAX(payment_installments) AS max_installments,
           SUM(payment_value)        AS total_payment_value
    FROM order_payments
    GROUP BY order_id
)
SELECT o.order_id,
       o.order_purchase_timestamp,
       o.order_estimated_delivery_date,
       o.customer_id,
       o.order_status,
       c.customer_state,
       i.n_items, i.n_sellers, i.total_price, i.total_freight, i.total_weight_g,
       fi.seller_state, fi.main_category,
       pay.first_payment_type, pay.max_installments, pay.total_payment_value,
       (o.order_estimated_delivery_date::date
        - o.order_purchase_timestamp::date)               AS est_delivery_days,
       EXTRACT(HOUR FROM o.order_purchase_timestamp)::int AS purchase_hour,
       EXTRACT(DOW  FROM o.order_purchase_timestamp)::int AS purchase_dow,
       (c.customer_state = fi.seller_state)::int          AS same_state
FROM orders o
JOIN customers c        ON c.customer_id = o.customer_id
LEFT JOIN items i       ON i.order_id   = o.order_id
LEFT JOIN first_item fi ON fi.order_id  = o.order_id
LEFT JOIN payments pay  ON pay.order_id = o.order_id;


-- Label: training and evaluation only, never a model input.
CREATE OR REPLACE VIEW order_labels AS
SELECT order_id,
       (order_delivered_customer_date > order_estimated_delivery_date)::int AS is_late
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;




-----------------------------------------------------------

-- SELECT COUNT(*)                      AS n_rows,
--        COUNT(DISTINCT order_id)      AS n_orders,
--        (SELECT COUNT(*) FROM orders) AS n_orders_table
-- FROM order_features;

--  n_rows | n_orders | n_orders_table 
-- --------+----------+----------------
--   99441 |    99441 |          99441
-- (1 row)