"""Batch job: read, validate, predict and write results in a single transaction."""

import logging
import json
import joblib
import sqlalchemy
from pathlib import Path
from datetime import datetime, timezone
from ensurepip import version
from sys import version
from .db import get_engine
from .config import load_settings
from .features import read_features
from .validate import validate


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_batch(engine, settings, start, end, force=False):
    started_at=datetime.now(timezone.utc)
    model_path=Path(settings.config["model_dir"])
    metadata_path=model_path.parent / f"{model_path.stem}_metadata.json"
    
    with metadata_path.open(encoding="utf-8") as f:
        meta = json.load(f)
    print(f"Using model version: {meta['model_version']}, trained at: {meta['trained_at']}")

    pipe=joblib.load(model_path / f"model_{meta['model_version']}.joblib")

    with engine.begin() as conn:  
        if conn.execute(sqlalchemy.text(
        f"""
            SELECT EXISTS (
                SELECT 1 FROM batch_runs
                WHERE window_start = :start AND window_end = :end
                AND model_version = :version
                AND status = 'succeeded'
            );
        """), {"start": start, "end": end, "version": meta["model_version"]}) and not force:
            logger.info("already processed"); return
        else:
            run_id=conn.execute(sqlalchemy.text(
            f"""
                INSERT INTO batch_runs(window_start, window_end, model_version, status, started_at)
                VALUES (:start, :end, :version, 'running', :started_at)
                RETURNING run_id;
            """), {"start": start, "end": end, "version": meta["model_version"], "started_at": started_at}).scalar_one()

    df = read_features(engine, start, end)
    valid, rejected = validate(df)
    print(f"{len(valid)} valid rows, {len(rejected)} rejected rows")
    rows_read=len(df)
    rows_valid=len(valid)
    rows_rejected=len(rejected)
    rows_written=0
    try:
        with engine.begin() as conn:               
            predicted_proba=pipe.predict_proba(valid)[:, 1]
            predicted_label=(predicted_proba >= 0.5).astype(int)
            predicted_at=datetime.now(timezone.utc)

            rows = [
                {"oid": o, "ver": version, "p": float(p), "lab": int(l), "at": predicted_at, "run": run_id}
                for o, p, l in zip(valid["order_id"], predicted_proba, predicted_label)
            ]
            conn.execute(sqlalchemy.text(
                "INSERT INTO order_predictions(order_id, model_version, predicted_proba, predicted_label, predicted_at, run_id) "
                "VALUES (:oid, :ver, :p, :lab, :at, :run)"
            ), rows)
            rows_written=len(rows)
            
            for r_row in rejected.iterrows():
                conn.execute(sqlalchemy.text(
                    f"""
                        INSERT INTO rejected_records(run_id, order_id, reason)
                        VALUES (:run_id, :order_id, :reason);
                    """), {"run_id": run_id, "order_id": r_row[1]["order_id"], "reason": r_row[1]["reason"]})           
            finished_at=datetime.now(timezone.utc)

            conn.execute(sqlalchemy.text(
                f"""
                    INSERT INTO batch_runs(window_start, window_end, model_version, status, 
                    rows_read, rows_valid, rows_rejected, rows_written, started_at, finished_at)
                    VALUES (:start, :end, :version, 'succeeded', 
                    :rows_read, :rows_valid, :rows_rejected, :rows_written, :started_at, :finished_at)
                """), {"start": start, "end": end, "version": meta["model_version"], "rows_read": rows_read,
                       "rows_valid": rows_valid, "rows_rejected": rows_rejected, "rows_written": rows_written, 
                       "started_at": started_at, "finished_at": finished_at})

        print("Batch job completed successfully!")
    except Exception as error:
        with engine.begin() as conn:
            conn.execute(sqlalchemy.text(
            f"""
                INSERT INTO batch_runs(window_start, window_end, model_version, status, 
                rows_read, rows_valid, rows_rejected, rows_written, started_at, error_message)
                VALUES (:start, :end, :version, 'failed', 
                :rows_read, :rows_valid, :rows_rejected, :rows_written, :started_at,:error)
            """), {"start": start, "end": end, "version": meta["model_version"], "rows_read": rows_read,
                   "rows_valid": rows_valid, "rows_rejected": rows_rejected, "rows_written": rows_written,
                   "started_at": started_at, "error": str(error)})
        raise error



def main(start, end, force):  
    print()
    print()  
    settings=load_settings()
    engine=get_engine(settings)
    print("db connection estabilisged successfully!")
    run_batch(engine, settings, start, end, force)
    print(f"Batch prediction completed for window {start} to {end}.")
    print(f"Results saved to the database. Use the 'summary' command to view details of this batch run.")
    print("Done!")

if __name__=='__main__':
    main(start='2018-07-01', end='2018-08-01', force=True)