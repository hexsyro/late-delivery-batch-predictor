"""Integration test: database to predictions, including safe reruns."""
import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import sqlalchemy

from src.batch_predictor.predict import run_batch

ROOT = Path(__file__).resolve().parents[2]
START = pd.Timestamp("2018-04-01")
END = pd.Timestamp("2018-04-09")

VALID_IDS = [f"o{i:02d}" for i in range(1, 15)]
EXPECTED_REJECTIONS = {
    "o15": "Invalid customer_state values found.",
    "o16": "Invalid customer_state values found.",
    "o17": "Null values found in customer_state column.",
    "o18": "Negative values found in total_price column.",
    "o19": "Negative values found in total_price column.",
    "o20": "Negative values found in total_freight column.",
}


@pytest.fixture
def db(test_engine):
    """Test database with the tables from conftest, plus the feature views."""
    sql = (ROOT / "sql" / "04_order_features.sql").read_text(encoding="utf-8")
    with test_engine.begin() as conn:
        conn.exec_driver_sql(sql)
    return test_engine


@pytest.fixture
def settings(tiny_pipeline, tmp_path):
    """Lay the tiny model out the way run_batch expects to find it."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    version = tiny_pipeline["meta"]["model_version"]
    shutil.copy(tiny_pipeline["model_path"], models_dir / f"model_{version}.joblib")

    meta = {**tiny_pipeline["meta"], "trained_at": "2026-01-01T00:00:00+00:00"}
    (tmp_path / "models_metadata.json").write_text(json.dumps(meta), encoding="utf-8")

    return SimpleNamespace(config={"model_dir": str(models_dir)})


def seed_orders(engine):
    """20 orders in one window: 14 valid, 6 invalid (see EXPECTED_REJECTIONS)."""
    customers, orders, items = [], [], []
    for i in range(1, 21):
        oid, cid = f"o{i:02d}", f"c{i:02d}"
        bought = datetime(2018, 4, 1, 10) + timedelta(hours=8 * i)

        state = ["SP", "RJ", "MG"][i % 3]
        price, freight = 50.0 + i, 10.0
        if i in (15, 16):
            state = "XX"
        elif i == 17:
            state = None
        elif i in (18, 19):
            price = -5.0
        elif i == 20:
            freight = -2.0

        customers.append({"c": cid, "s": state})
        orders.append({"o": oid, "c": cid, "b": bought, "e": bought + timedelta(days=20)})
        items.append({"o": oid, "d": bought + timedelta(days=3), "p": price, "f": freight})

    with engine.begin() as conn:
        conn.execute(sqlalchemy.text(
            "INSERT INTO sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state) "
            "VALUES ('s1', 1000, 'sao paulo', 'SP')"))
        conn.execute(sqlalchemy.text(
            "INSERT INTO products (product_id, product_category_name, product_weight_g) "
            "VALUES ('p1', 'toys', 500)"))
        conn.execute(sqlalchemy.text(
            "INSERT INTO customers (customer_id, customer_zip_code_prefix, customer_state) "
            "VALUES (:c, 1000, :s)"), customers)
        conn.execute(sqlalchemy.text(
            "INSERT INTO orders (order_id, customer_id, order_status, "
            "order_purchase_timestamp, order_estimated_delivery_date) "
            "VALUES (:o, :c, 'delivered', :b, :e)"), orders)
        conn.execute(sqlalchemy.text(
            "INSERT INTO order_items (order_id, order_item_id, product_id, seller_id, "
            "shipping_limit_date, price, freight_value) "
            "VALUES (:o, 1, 'p1', 's1', :d, :p, :f)"), items)


def snapshot(engine):
    """Everything the job writes, as plain tuples, so two snapshots can be compared."""
    queries = {
        "predictions": "SELECT order_id, model_version, predicted_proba, predicted_label, run_id "
                       "FROM order_predictions ORDER BY order_id",
        "rejected": "SELECT order_id, reason FROM rejected_records ORDER BY order_id",
        "runs": "SELECT run_id, status, rows_read, rows_valid, rows_rejected, rows_written "
                "FROM batch_runs ORDER BY run_id",
    }
    with engine.connect() as conn:
        return {
            name: [tuple(r) for r in conn.execute(sqlalchemy.text(sql)).all()]
            for name, sql in queries.items()
        }


@pytest.mark.integration
def test_batch_run_writes_expected_rows_and_rerun_changes_nothing(db, settings):
    seed_orders(db)

    run_batch(db, settings, START, END, force=False)
    first = snapshot(db)

    # order_predictions: only the 14 valid orders
    assert [p[0] for p in first["predictions"]] == VALID_IDS
    assert all(p[1] == "test" for p in first["predictions"])
    assert all(0 <= p[2] <= 1 for p in first["predictions"])
    assert all(p[3] in (0, 1) for p in first["predictions"])

    # rejected_records: the 6 invalid orders, each with its reason
    assert dict(first["rejected"]) == EXPECTED_REJECTIONS

    # batch_runs: exactly one run, succeeded, with the right counts
    assert len(first["runs"]) == 1
    run_id, status, rows_read, rows_valid, rows_rejected, rows_written = first["runs"][0]
    assert status == "succeeded"
    assert (rows_read, rows_valid, rows_rejected, rows_written) == (20, 14, 6, 14)
    assert {p[4] for p in first["predictions"]} == {run_id}

    # same window again, no force: nothing may change
    run_batch(db, settings, START, END, force=False)
    assert snapshot(db) == first


@pytest.mark.integration
def test_forced_rerun_creates_no_duplicate_predictions(db, settings):
    seed_orders(db)

    run_batch(db, settings, START, END, force=False)
    run_batch(db, settings, START, END, force=True)
    after = snapshot(db)

    ids = [p[0] for p in after["predictions"]]
    assert ids == VALID_IDS                      # still one row per order
    latest_run = max(r[0] for r in after["runs"])
    assert {p[4] for p in after["predictions"]} == {latest_run}   # rows point at the latest run
    assert all(r[1] == "succeeded" for r in after["runs"])