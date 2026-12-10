"""Run summary builder (console output and JSON report)."""
import json
from pathlib import Path

def build_summary(run_id, window, rows_read, rows_valid, rows_rejected, rows_written, finished_at):
    summary = {
        "run_id": run_id,
        "window": window,
        "rows_read": rows_read,
        "rows_valid": rows_valid,
        "rows_rejected": rows_rejected,
        "rows_written": rows_written,
        "finished_at": finished_at.isoformat(),
    }
    json_path = Path("logs") / f"batch_summary_{run_id}.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Summary saved to {json_path.resolve()}")
    return summary