"""Run summary builder (console output and JSON report)."""
import json
import sqlalchemy
from pathlib import Path
from .db import get_engine
from .config import load_settings
import logging
from .logging_setup import setup_logging

logger = logging.getLogger(__name__)

def build_summary(engine, run_id):
    with engine.connect() as conn:
        window_start,window_end,status,version,rows_valid,started_at,finished_at,error=conn.execute(sqlalchemy.text("""
            SELECT window_start, window_end, status, model_version, rows_valid, started_at, finished_at, error_message
            FROM batch_runs WHERE run_id=:run_id"""), {"run_id":run_id}).one()
        by_reason = conn.execute(sqlalchemy.text(
            "SELECT reason, COUNT(*) FROM rejected_records WHERE run_id=:run_id GROUP BY reason"), {"run_id":run_id}).all()


    window = f"{window_start} - {window_end}"
    status,
    rows_valid,
    version,
    duration= f"{started_at} - {finished_at}"
    if not finished_at:
        duration="batch jobb didn't end well"
    if not error:
        error="there weren't any errors"

    summary = {
        "run_id": run_id,
        "window": window,
        "model_version": version,
        "status": status,
        "rows_valid": rows_valid,
        "rows_rejected": {reason: n for reason, n in by_reason},
        "duration": duration,
        "error":error
    }
    json_path = Path("reports") / f"batch_summary_run{run_id}.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, default=str)
    logger.info(f"Summary saved to {json_path.resolve()}")
    return summary


def main(run_id):
    logger.info("")
    setup_logging()
    settings=load_settings()
    engine=get_engine(settings)
    logger.info(build_summary(engine, run_id))

if __name__=='__main__':
    main()