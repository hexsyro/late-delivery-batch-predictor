"""Idempotent CSV-to-PostgreSQL loader (staging table + ON CONFLICT DO NOTHING)."""

import pandas as pd
import sqlalchemy
from .db import get_engine
from .config import load_settings


def load_csv(settings, engine, csv_path, table, key_columns, date_columns):
    csv_path=f"{settings.data_dir}/{csv_path}"
    df = pd.read_csv(csv_path)
    df = df.drop(columns=["product_name_lenght", "product_description_lenght"], errors="ignore")

    for col in date_columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    print(table, df.dtypes[date_columns])

    with engine.begin() as conn:
        df.to_sql('staging_tb', conn, if_exists="replace", index=False)

        cols = ", ".join(df.columns)
        keys = ", ".join(key_columns)

        sql = f"""
            INSERT INTO {table} ({cols})
            SELECT {cols} FROM staging_tb
            ON CONFLICT ({keys}) DO NOTHING
        """
        conn.execute(sqlalchemy.text(sql))    
        conn.execute(sqlalchemy.text("DROP TABLE staging_tb"))


def load_all(settings, engine, TABLES):
    for csv_path, table, keys, dates in TABLES:
        load_csv(settings, engine, csv_path, table, keys, dates)

    pd.read_sql("SELECT COUNT(*) FROM customers", engine).to_csv(f"{settings.data_processed_dir}/customers_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM orders", engine).to_csv(f"{settings.data_processed_dir}/orders_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM order_items", engine).to_csv(f"{settings.data_processed_dir}/order_items_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM order_payments", engine).to_csv(f"{settings.data_processed_dir}/order_payments_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM products", engine).to_csv(f"{settings.data_processed_dir}/products_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM sellers", engine).to_csv(f"{settings.data_processed_dir}/sellers_count.csv", index=False)
    pd.read_sql("SELECT COUNT(*) FROM product_category_translation", engine).to_csv(f"{settings.data_processed_dir}/product_category_translation_count.csv", index=False)    
    print("data counts saved successfully!")

if __name__=='__main__':
    TABLES = [
        ("olist_customers_dataset.csv", "customers", ["customer_id"], []),
        ("olist_sellers_dataset.csv", "sellers", ["seller_id"], []),
        ("olist_products_dataset.csv", "products", ["product_id"], []),
        ("product_category_name_translation.csv", "product_category_translation",
        ["product_category_name"], []),
        ("olist_orders_dataset.csv", "orders", ["order_id"],
        ["order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date"]),
        ("olist_order_items_dataset.csv", "order_items", ["order_id", "order_item_id"],
        ["shipping_limit_date"]),
        ("olist_order_payments_dataset.csv", "order_payments",
        ["order_id", "payment_sequential"], []),
    ]

    settings=load_settings()
    print("settings loaded successfully!")
    engine=get_engine(settings)
    print("db connection established successfully!")
    load_all(settings, engine, TABLES)
    print("all data loaded successfully!")
    print("Done!")