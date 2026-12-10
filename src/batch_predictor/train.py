"""Trains the model, compares it with a baseline, saves the pipeline with metadata."""

import json
import sklearn
import joblib
from pathlib import Path
from datetime import datetime, timezone
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score
from .pipeline import build_pipeline
from .validate import validate
from .evaluate import evaluate_pipeline
from .features import split_train_eval, read_features
from .config import load_settings
from .db import get_engine



def train_model(settings, pipeline, train, eval, numerical, categorical):
    """Trains the model, compares it with a baseline, saves the pipeline with metadata."""
    X_eval, y_eval = eval.drop(columns="is_late"), eval["is_late"]
    X_train, y_train = train.drop(columns="is_late"), train["is_late"]

    X_train.to_csv(Path(settings.config["data_processed_dir"]) / "X_train.csv", index=False)
    y_train.to_csv(Path(settings.config["data_processed_dir"]) / "y_train.csv", index=False)
    X_eval.to_csv(Path(settings.config["data_processed_dir"]) / "X_eval.csv", index=False)
    y_eval.to_csv(Path(settings.config["data_processed_dir"]) / "y_eval.csv", index=False)

    model_path=Path(settings.config["model_dir"])
    baseline=DummyClassifier(strategy="prior").fit(X_train,y_train)
    baseline_score=roc_auc_score(y_eval, baseline.predict_proba(X_eval)[:, 1])
    print(f"Baseline ROC-AUC score: {baseline_score:.4f}")

    pipeline.fit(X_train, y_train)
    print("Pipeline fitted successfully!")
    metrics = evaluate_pipeline(pipeline, X_eval, y_eval)
    metrics = {k: float(v) for k, v in metrics.items()}
    print("Metrics:", metrics)

    if metrics["roc_auc"] < baseline_score:
        raise ValueError(f"Model did not beat the baseline score of {baseline_score}.")
    
    # Save the pipeline with metadata
    version = "v1"
    joblib.dump(pipeline, model_path / f"model_{version}.joblib")
    print(f"Pipeline saved to {model_path}")

    metadata = {
        "model_version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_window": X_train["order_purchase_timestamp"].min().strftime("%Y-%m-%d") + 
        " to " + X_train["order_purchase_timestamp"].max().strftime("%Y-%m-%d"),
        "evaluation_window": {"start": X_eval["order_purchase_timestamp"].min().strftime("%Y-%m-%d"), 
                              "end": X_eval["order_purchase_timestamp"].max().strftime("%Y-%m-%d")},
        "features": {
            "numeric": numerical,
            "categorical": categorical,
        },
        "metrics": metrics,
        "sklearn_version": sklearn.__version__,
    }
    metadata_path = model_path.parent / f"{model_path.stem}_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f)    
    print(f"Metadata saved to {metadata_path}")
    return metadata



def main():
    print()
    print()
    settings=load_settings()
    train_start=settings.config["training"]["train_start_date"]
    train_end=settings.config["training"]["train_end_date"]
    eval_end=settings.config["batches"]["first_batch_start"]
    
    engine=get_engine(settings)
    print("db connection estabilisged successfully!")

    df=read_features(engine, start=train_start, end=eval_end, training=True)
    print("Dataframe returned successfully!")
    print(f"{len(df)} rows read from the database.")
    print(df["is_late"].value_counts(normalize=True))

    valid, rejected = validate(df)
    print(f"Valid records: {len(valid)}, Rejected records: {len(rejected)}")
    valid.to_csv(Path(settings.config["data_processed_dir"]) / "valid_records.csv", index=False)

    numerical=valid.select_dtypes(include=["int64", "float64"]).drop(columns=["is_late"]).columns.tolist()
    categorical=valid.select_dtypes(include=["object", "category"]).columns.tolist()
    print(f"Numerical features: {numerical}")
    print(f"Categorical features: {categorical}")
    pipeline=build_pipeline(numerical, categorical)
    print("Pipeline built successfully!")

    train, eval=split_train_eval(valid, train_end_ts=train_end, eval_end_ts=eval_end)
    print("input data splitted into train and evaluation sets successfully!")
    print(f"Train set: {len(train)} rows, Evaluation set: {len(eval)} rows")

    train_model(settings, pipeline, train, eval, numerical, categorical)
    print("Model trained and saved successfully!")
    print("Done!")

if __name__=='__main__':
    main()