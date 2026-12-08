"""Input validation: required columns, types and allowed values; splits valid and rejected rows."""
import pandas as pd
from sklearn.metrics import recall_score,average_precision_score, roc_auc_score

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def evaluate_pipeline(pipeline, X_test, y_test):
    print("Multimodal pipeline fitted successfully! Features out:", pipeline.named_steps["prep"].get_feature_names_out())

    pred = pipeline.predict(X_test); proba = pipeline.predict_proba(X_test)[:, 1]

    return {"recall": recall_score(y_test, pred), 
            "roc_auc": roc_auc_score(y_test, proba), 
            "pr_auc": average_precision_score(y_test, proba)}

def validate(df):
    REQUIRED = ["order_id", "order_purchase_timestamp", "customer_state"]
    allowed_states = {'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG',
                      'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'}

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    date_cols = ["order_purchase_timestamp", "order_estimated_delivery_date"]
    num_cols = [
        "n_items", "n_sellers", "total_price", "total_freight", "total_weight_g",
        "max_installments", "total_payment_value", "est_delivery_days",
        "purchase_hour", "purchase_dow", "same_state",
    ]
    df = df.assign(
        **{c: pd.to_datetime(df[c], errors="coerce") for c in date_cols if c in df.columns},
        **{c: pd.to_numeric(df[c], errors="coerce") for c in num_cols if c in df.columns},
    )

    checks = [
        (df["order_id"].isnull(),                     "Null values found in order_id column."),
        (df["order_purchase_timestamp"].isnull(),     "Null values found in order_purchase_timestamp column."),
        (df["customer_state"].isnull(),               "Null values found in customer_state column."),
        (~df["customer_state"].isin(allowed_states),  "Invalid customer_state values found."),
        (df["total_price"] < 0,                       "Negative values found in total_price column."),
        (df["total_freight"] < 0,                     "Negative values found in total_freight column."),
        (df["total_weight_g"] < 0,                    "Negative values found in total_weight_g column."),
    ]

    rejected = []
    bad = pd.Series(False, index=df.index)

    for mask, text in checks:
        new = mask & ~bad
        if new.any():
            for inval_id in df.loc[new, "order_id"].tolist():
                rejected.append({"order_id": inval_id, "reason": text})
            bad = bad | new

    valid = df[~bad]

    return valid, pd.DataFrame(rejected, columns=["order_id", "reason"])