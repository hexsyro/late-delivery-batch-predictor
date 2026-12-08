"""Trains the model, compares it with a baseline, saves the pipeline with metadata."""

import json
import pandas as pd
import sklearn
import joblib
from datetime import datetime, timezone
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score
from .pipeline import build_pipeline
from .validate import evaluate_pipeline
from .features import split_train_eval
from .config import load_settings


def train_model(pipeline, train, eval):
    """Trains the model, compares it with a baseline, saves the pipeline with metadata."""
    X_eval, y_eval = eval.drop(columns="is_late"), eval["is_late"]
    X_train, y_train = train.drop(columns="is_late"), train["is_late"]
    
    model_path=settings.model_dir
    baseline=DummyClassifier(strategy="prior").fit(X_train,y_train)
    baseline_score=roc_auc_score(y_eval, baseline.predict_proba(X_eval)[:, 1])

    pipeline.fit(X_train, y_train)
    metrics = evaluate_pipeline(pipeline, X_eval, y_eval)
    print("Metrics:", metrics)

    if metrics["roc_auc"] < baseline_score:
        raise ValueError(f"Model did not beat the baseline score of {baseline_score}.")
    
    # Save the pipeline with metadata
    version = "v1"
    joblib.dump(pipeline, model_path/ f"model_{version}.joblib")
    print(f"Pipeline saved to {model_path} folder.")

    metadata = {
        "model_version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_window": X_train.index.min().strftime("%Y-%m-%d") + " to " + X_train.index.max().strftime("%Y-%m-%d"),
        "evaluation_window": {"start": X_eval.index.min().strftime("%Y-%m-%d"), "end": X_eval.index.max().strftime("%Y-%m-%d")},
        "features": {
            "numeric": pipeline.numeric_features,
            "categorical": pipeline.categorical_features,
        },
        "metrics":metrics,        
        "sklearn_version": sklearn.__version__,
    }
    with open(model_path / f"{model_path.stem}_metadata.json", "w") as f:
        json.dump(metadata, f)

def bake_report(pipe, numeric, categorical):
    return {"numeric": list(numeric), "categorical": list(categorical)}



if __name__=='__main__':
    settings=load_settings()
    df=pd.read_sql_query("SELECT * FROM customers; SELECT * FROM orders;" \
    "SELECT * FROM order_items; SELECT * FROM order_payments; SELECT * FROM products; " \
    "SELECT * FROM sellers; SELECT * FROM product_category_translation;", 'sqlite:///data/processed/olist.db')
    train, eval=split_train_eval(df, train_end=f'{df["order_purchase_timestamp"].max()-pd.DateOffset(months=1)}')
    pipeline=build_pipeline(numerical, categorical)
    print()
    print()
    train_model(pipeline, train, eval)