"""Reads the one-row-per-order feature set for a purchase-date window."""
import pandas as pd
import sqlalchemy

def read_features(engine, start, end):
    sql_path='sql/04_order_features.sql'
    sql_script =pd.read_sql(sql_path)
    with engine.begin() as conn:
        conn.execute(sqlalchemy.text(sql_script))    
        df = pd.read_sql(conn.execute(sqlalchemy.text(
        f"""
            SELECT f.*,
                l.is_late
            FROM order_features f
            JOIN order_labels l ON l.order_id = f.order_id
            WHERE f.order_purchase_timestamp >= :${start}
            AND f.order_purchase_timestamp <  :${end};
        """)))
    return df
        

def split_train_eval(
    df: pd.DataFrame, train_end: str | pd.Timestamp
) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_end_ts = pd.Timestamp(train_end)
    eval_end_ts = train_end_ts + pd.DateOffset(months=1)

    # Keep only delivered orders with a valid ground-truth label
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
