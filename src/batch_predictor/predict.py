"""Batch job: read, validate, predict and write results in a single transaction."""

import json
import joblib
import sqlalchemy
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
from .db import get_engine
from .config import load_settings
from .features import read_features
from .validate import validate
import logging
from .logging_setup import setup_logging

logger = logging.getLogger(__name__)


def run_batch(engine, settings, start, end, force=False):
    started_at=datetime.now(timezone.utc)
    model_path=Path(settings.config["model_dir"])
    metadata_path=model_path.parent / f"{model_path.stem}_metadata.json"
    
    with metadata_path.open(encoding="utf-8") as f:
        meta = json.load(f)
    logger.info(f"Using model version: {meta['model_version']}, trained at: {meta['trained_at']}")

    pipe=joblib.load(model_path / f"model_{meta['model_version']}.joblib")

    with engine.begin() as conn:  
        already_succeeded = conn.execute(sqlalchemy.text("""
            SELECT EXISTS (
                SELECT 1 FROM batch_runs
                WHERE window_start = :start AND window_end = :end
                  AND model_version = :version
                  AND status = 'succeeded'
            )
        """), {"start": start, "end": end, "version": meta["model_version"]}).scalar_one()
        if already_succeeded and not force:
            logger.info("already processed"); return

        run_id=conn.execute(sqlalchemy.text("""
            INSERT INTO batch_runs(window_start, window_end, model_version, status, started_at)
            VALUES (:start, :end, :version, 'running', :started_at)
            RETURNING run_id
        """),
        {"start": start, "end": end, "version": meta["model_version"], "started_at": started_at}).scalar_one()

    df = read_features(engine, start, end)
    valid, rejected = validate(df)
    logger.info(f"{len(valid)} valid rows, {len(rejected)} rejected rows")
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
                {"oid": o, "ver": meta["model_version"], "p": float(p), "lab": int(l), "at": predicted_at, "run": run_id}
                for o, p, l in zip(valid["order_id"], predicted_proba, predicted_label)
            ]

            base="""INSERT INTO order_predictions(order_id, model_version, predicted_proba, predicted_label, predicted_at, run_id)
                    VALUES (:oid, :ver, :p, :lab, :at, :run)"""
            if force:
                sql_pred = base + """ ON CONFLICT (order_id, model_version) DO UPDATE SET model_version = EXCLUDED.model_version,
                predicted_proba = EXCLUDED.predicted_proba,
                predicted_label = EXCLUDED.predicted_label,
                predicted_at = EXCLUDED.predicted_at,
                run_id = EXCLUDED.run_id"""
            else:
                sql_pred = base + " ON CONFLICT (order_id, model_version) DO NOTHING"
            conn.execute(sqlalchemy.text(sql_pred), rows)
            rows_written=len(rows)
            
            for r_row in rejected.iterrows():
                conn.execute(sqlalchemy.text(
                    f"""
                        INSERT INTO rejected_records(run_id, order_id, reason)
                        VALUES (:run_id, :order_id, :reason);
                    """), {"run_id": run_id, "order_id": r_row[1]["order_id"], "reason": r_row[1]["reason"]})           
            finished_at=datetime.now(timezone.utc)

            conn.execute(sqlalchemy.text("""
                UPDATE batch_runs
                SET status = 'succeeded',
                    rows_read = :rows_read,
                    rows_valid = :rows_valid,
                    rows_rejected = :rows_rejected,
                    rows_written = :rows_written,
                    finished_at = :finished_at,
                    error_message = NULL
                WHERE run_id = :run_id
            """), {"run_id": run_id, "rows_read": rows_read,
                   "rows_valid": rows_valid, "rows_rejected": rows_rejected,
                   "rows_written": rows_written, "finished_at": finished_at})

        logger.info(f"Batch job completed successfully for window {start} to {end} as run_id: {run_id}")
    except Exception as error:
        logger.exception(f"Batch job failed for run_id: {run_id}")
        with engine.begin() as conn:
            conn.execute(sqlalchemy.text("""
                UPDATE batch_runs
                SET status = 'failed',
                    rows_read = :rows_read,
                    rows_valid = :rows_valid,
                    rows_rejected = :rows_rejected,
                    rows_written = :rows_written,
                    finished_at = :finished_at,
                    error_message = :error
                WHERE run_id = :run_id
            """), {"run_id": run_id, "rows_read": rows_read,
                   "rows_valid": rows_valid, "rows_rejected": rows_rejected,
                   "rows_written": rows_written, "finished_at": datetime.now(timezone.utc),
                   "error": str(error)})
        raise error

def next_window(engine, first_start, days):
    with engine.connect() as conn:
        latest_end = conn.execute(
            sqlalchemy.text("SELECT MAX(window_end) FROM batch_runs WHERE status = 'succeeded'")
        ).scalar()
    start = pd.Timestamp(latest_end) if latest_end is not None else pd.Timestamp(first_start)
    end = start + pd.Timedelta(days=days)
    return start, end


def main(start, end, force,next):
    logger.info("")
    setup_logging()
    settings=load_settings()
    engine=get_engine(settings)

    if next:
        first_batch=settings.config["batches"]["first_batch_start"]
        days=settings.config["batches"]["window_days"]
        next_start, next_end= next_window(engine, first_batch, days)
        batch_end=pd.Timestamp(settings.config["batches"]["batch_end"])
        if batch_end>next_end:
            run_batch(engine, settings, next_start, next_end, force=True)
            logger.info(f"Batch prediction completed for window {next_start} to {next_end}.")
        else:
            logger.info(f"There is no database records for window {next_start} to {next_end}.")
            return
    else:
        run_batch(engine, settings, start, end, force)
        logger.info(f"Batch prediction completed for window {start} to {end}.")

    logger.info("")
    logger.info(f"Results saved to the database. Use the 'summary' command to view details of this batch run.")
    logger.info("check logging info on 'logs' folder")

if __name__=='__main__':
    main(start='2018-07-01', end='2018-08-01', force=True, next=False)