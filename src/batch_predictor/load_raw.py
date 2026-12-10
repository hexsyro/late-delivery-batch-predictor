"""Idempotent CSV-to-PostgreSQL loader (staging table + ON CONFLICT DO NOTHING)."""

import pandas as pd
import sqlalchemy
from pathlib import Path
from .db import get_engine
from .config import load_settings


def load_csv(settings, engine, csv_path, table, key_columns, date_columns):
    csv_path=Path(f"{settings.config['data_dir']}/{csv_path}")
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
    save_path=Path(settings.config['data_processed_dir'])
    save_path.mkdir(parents=True, exist_ok=True)
    for csv_path, table, keys, dates in TABLES:
        load_csv(settings, engine, csv_path, table, keys, dates)

    names = pd.read_sql(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
        "ORDER BY table_name",
        engine,
    )["table_name"].tolist()

    rows = []
    for t in names:
        n = pd.read_sql(f"SELECT COUNT(*) AS n FROM {t}", engine)["n"].iloc[0]
        rows.append({"table_name": t, "n_rows": int(n)})

    pd.DataFrame(rows).to_csv(save_path / "record_counts.csv", index=False)
    print("data counts saved successfully!")

def main():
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

if __name__=='__main__':
    main()