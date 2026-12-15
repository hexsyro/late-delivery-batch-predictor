#!/usr/bin/env bash
# Wrapper invoked by cron / Task Scheduler to process the next batch window.
#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/absolute/path/to/late-delivery-batch-predictor"
VENV_DIR="$PROJECT_DIR/.venv"

# (b) go to the project folder, so config/config.yaml and .env are found
cd "$PROJECT_DIR"
mkdir -p logs

{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S') scheduled run started ==="

  # (a) activate the venv by absolute path
  source "$VENV_DIR/bin/activate"

  # (c) process the next window
  batch-predictor predict --next

  echo "=== $(date '+%Y-%m-%d %H:%M:%S') scheduled run finished ==="
} >> "$PROJECT_DIR/logs/cron.log" 2>&1



chmod +x scripts/run_scheduled_batch.sh
./scripts/run_scheduled_batch.sh
tail -n 20 logs/cron.log