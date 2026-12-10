"""Reads the one-row-per-order feature set for a purchase-date window."""
import pandas as pd
import sqlalchemy
from pathlib import Path


def read_features(engine, start, end, training=False):
    print(f"Reading features for window {start} to {end}...")
    sql_path=Path(__file__).resolve().parents[2]/ "sql" / '04_order_features.sql'
    sql_script =sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(sqlalchemy.text(sql_script))    
        if training:
            df = pd.read_sql(sqlalchemy.text(
            f"""
                SELECT f.*,
                    l.is_late
                FROM order_features f
                JOIN order_labels l ON l.order_id = f.order_id
                WHERE f.order_purchase_timestamp >= :start
                AND f.order_purchase_timestamp <  :end;
            """), conn, params={"start": start, "end": end})
        else:
            df = pd.read_sql(sqlalchemy.text(
            f"""
                SELECT f.* FROM order_features f
                WHERE f.order_purchase_timestamp >= :start
                AND f.order_purchase_timestamp < :end;
            """), conn, params={"start": start, "end": end})

    return df
        

def split_train_eval(df, train_end_ts: pd.Timestamp, eval_end_ts: pd.Timestamp):
    """Splits the dataframe into training and evaluation sets based on the configured date range."""
    
    delivered = df[
        (df["order_status"] == "delivered") & (df["is_late"].notna())
    ].copy()
    delivered["is_late"] = delivered["is_late"].astype(int)

    # Sort chronologically to guarantee temporal order without shuffling
    delivered = delivered.sort_values("order_purchase_timestamp").reset_index(drop=True)

    train = delivered[delivered["order_purchase_timestamp"] < train_end_ts].copy()
    evaluation = delivered[
        (delivered["order_purchase_timestamp"] >= train_end_ts)
        & (delivered["order_purchase_timestamp"] < eval_end_ts)
    ].copy()

    return train, evaluation
