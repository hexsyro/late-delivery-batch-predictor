"""Batch job: read, validate, predict and write results in a single transaction."""

import json
import joblib
from pathlib import Path
import pandas as pd
import sqlalchemy
from datetime import datetime, timezone
from .db import get_engine
from .config import load_settings
from .features import read_features, split_train_eval
from .validate import validate

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_batch(engine, settings, start, end, force=False):
    started_at=datetime.now(timezone.utc)
    model_path=settings.model_dir
    
    with Path(model_path / f"{model_path.stem}_metadata.json").open(encoding="utf-8") as f:
        meta = json.load(f)

    pipe=joblib.load(model_path / f"model_{meta["version"]}.joblib")

    with engine.begin() as conn:  
        if conn.execute(sqlalchemy.text(
        f"""
            SELECT EXISTS (
                SELECT 1 FROM batch_runs
                WHERE window_start = {start} AND window_end = {end}
                AND model_version = {meta["version"]}
                AND status = 'succeeded'
            );
        """)) and not force:
            logger.info("already processed"); return
        else:
            run_id=conn.execute(sqlalchemy.text(
            f"""
                INSERT INTO batch_runs(window_start, window_end, model_version, status, started_at)
                VALUES ({start}, {end}, {meta["version"]}, 'running',{started_at})
                ON CONFLICT (order_id, model_version) DO NOTHING
                RETURNING run_id;
            """))

    df = read_features(engine, start, end)
    valid, rejected = validate(df)
    rows_read=len(df)
    rows_valid=len(valid)
    rows_rejected=len(rejected)
    rows_written=0
    try:
        with engine.begin() as conn:
            for v_row in valid.iterrows():                
                predicted_proba=pipe.predict_proba(v_row)
                predicted_at=datetime.now(timezone.utc)
                predicted_label=pipe.predict(v_row)

                conn.execute(sqlalchemy.text(
                    f"""
                        INSERT INTO order_predictions({v_row["order_id"]}, {meta["version"]}, 
                        {predicted_proba},{predicted_label},{predicted_at},{run_id})
                    """))
                rows_written=+1
            
            for r_row in rejected.iterrows():
                conn.execute(sqlalchemy.text(
                    f"""
                        INSERT INTO rejected_records(run_id, order_id, reason)
                        VALUES ({run_id}, {r_row["order_id"]}, {r_row["reason"]});
                    """))           
            finished_at=datetime.now(timezone.utc)

            conn.execute(sqlalchemy.text(
                f"""
                    INSERT INTO batch_runs(window_start, window_end, model_version, status, 
                    rows_read, rows_valid, rows_rejected, rows_written, started_at, finished_at)
                    VALUES ({start}, {end}, {meta["version"]}, 'succeeded', 
                    {rows_read}, {rows_valid}, {rows_rejected}, {rows_written}, {started_at}, {finished_at})
                    ON CONFLICT (order_id, model_version) DO NOTHING;
                """))
    except ValueError as error:
        with engine.begin() as conn:
            conn.execute(sqlalchemy.text(
            f"""
                INSERT INTO batch_runs(window_start, window_end, model_version, status, 
                rows_read, rows_valid, rows_rejected, rows_written, started_at, error_message)
                VALUES ({start}, {end}, {meta["version"]}, 'failed', 
                {rows_read}, {rows_valid}, {rows_rejected}, {rows_written}, {started_at},{error})
                ON CONFLICT (order_id, model_version) DO NOTHING;
            """))
        raise ValueError



if __name__=='__main__':
    start='2017:04:03'
    end='2018:04:03'
    train_end='2018:01:03'
    settings=load_settings()
    engine=get_engine(settings)
    print("db connection estabilisged successfully!")
    df=read_features(engine, start, end)
    print("Dataframe returned successfully!")
    print(df["is_late"].value_counts(normalize=True))
    train, eval=split_train_eval(df, train_end)
    print("input data splitted into train and evaluation sets successfully!")