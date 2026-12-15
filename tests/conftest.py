"""Shared pytest fixtures: tiny trained pipeline and isolated test database."""
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import sklearn
import sqlalchemy
from dotenv import load_dotenv

from src.batch_predictor.pipeline import build_pipeline
from src.batch_predictor.db import get_engine

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]

NUMERIC = ["total_price", "total_freight", "n_items"]
CATEGORICAL = ["customer_state", "main_category"]
TABLES = [
    "rejected_records", "order_predictions", "batch_runs",
    "order_payments", "order_items", "orders",
    "product_category_translation", "products", "sellers", "customers",
]


# ---------- a) tiny trained pipeline in a temporary folder ----------

@pytest.fixture
def tiny_pipeline(tmp_path):
    rng = np.random.default_rng(42)
    n = 80

    df = pd.DataFrame({
        "total_price": rng.uniform(10, 200, n),
        "total_freight": rng.uniform(5, 40, n),
        "n_items": rng.integers(1, 5, n).astype(float),
        "customer_state": rng.choice(["SP", "RJ", "MG"], n),
        "main_category": rng.choice(["toys", "books", "beauty"], n),
    })
    df["is_late"] = (df["total_freight"] + rng.normal(0, 8, n) > 25).astype(int)
    df.loc[0, "total_price"] = np.nan          # a missing number on purpose

    pipe = build_pipeline(NUMERIC, CATEGORICAL)
    pipe.fit(df[NUMERIC + CATEGORICAL], df["is_late"])

    version = "test"
    model_path = tmp_path / f"model_{version}.joblib"
    meta_path = tmp_path / f"model_{version}.json"
    joblib.dump(pipe, model_path)

    meta = {
        "model_version": version,
        "features": {"numeric": NUMERIC, "categorical": CATEGORICAL},
        "threshold": 0.5,
        "sklearn_version": sklearn.__version__,
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return {"pipeline": pipe, "model_path": model_path, "meta_path": meta_path,
            "meta": meta, "data": df, "dir": tmp_path}


# ---------- b) clean schema in the TEST database ----------

@pytest.fixture
def test_engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    engine = sqlalchemy.create_engine(url)
    with engine.begin() as conn:
        conn.execute(sqlalchemy.text("CREATE TABLE IF NOT EXISTS orders_t (id INT PRIMARY KEY)"))
        conn.execute(sqlalchemy.text("DROP VIEW IF EXISTS order_labels CASCADE"))
        conn.execute(sqlalchemy.text("DROP VIEW IF EXISTS order_features CASCADE"))
        for table in TABLES:
            conn.execute(sqlalchemy.text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))

        for sql_name in ("01_create_tables.sql", "02_create_prediction_tables.sql"):
            conn.exec_driver_sql((ROOT / "sql" / sql_name).read_text(encoding="utf-8"))
    yield engine
    with engine.begin() as conn:
        conn.execute(sqlalchemy.text("DROP TABLE orders_t"))
        conn.execute(sqlalchemy.text("DROP VIEW IF EXISTS order_labels CASCADE"))
        conn.execute(sqlalchemy.text("DROP VIEW IF EXISTS order_features CASCADE"))
        for table in TABLES:
            conn.execute(sqlalchemy.text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
    engine.dispose()