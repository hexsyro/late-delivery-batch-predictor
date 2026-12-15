# 📦 Late-Delivery Batch Predictor

**A configurable, rerun-safe batch prediction system for identifying orders at risk of late delivery.**

The system reads order data from PostgreSQL, validates each row, estimates the probability that an order will arrive **after its estimated delivery date**, and stores predictions with a model version and timestamp. Run status and row counts are recorded in PostgreSQL; detailed summaries can be generated for individual runs.

This project demonstrates a practical batch-ML workflow: data loading, model training, scheduled inference, validation, persistent results, and run-level reporting.

---

## 🎯 Project Questions

- **Can late deliveries be flagged at purchase time?** This is the intended use, but the current `v1` is not ready for that claim: its metadata includes order IDs, customer IDs, and order status. Remove features unavailable at purchase time, retrain, and re-evaluate before deployment.
- **Does the model beat a base-rate baseline?** On the recorded time-based evaluation, the pipeline reached ROC-AUC `0.7188` versus `0.5000` for the class-prior baseline, with PR-AUC `0.2877`. However, recall at the current `0.50` threshold was `0.0000`, so it did not flag any late orders at that threshold.
- **Are repeated batch runs safe?** Yes. A successful run with the same window and model version is skipped by default; the `(order_id, model_version)` key prevents duplicate prediction rows. `--force` updates existing predictions, while a new model version gets its own rows.
- **Are invalid records handled clearly?** Row-level validation failures are written to `rejected_records` with a reason, while valid rows in that batch can still be scored. Missing required columns are a batch-level error rather than a row rejection.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    CSV[Olist CSV files] -->|load-data| DB[(PostgreSQL)]
    DB --> RAW[Raw orders and related tables]
    SCHED[Scheduler<br/>cron or Task Scheduler] -->|predict --next| JOB[Scheduled batch job]
    RAW --> FEATURES[Create purchase-time features]
    JOB --> FEATURES
    FEATURES --> VALIDATE{Validate each order}
    VALIDATE -->|Invalid| REJECTED[(rejected_records)]
    VALIDATE -->|Valid| MODEL[Load saved scikit-learn pipeline]
    MODEL --> PREDICT[Predict late-delivery probability]
    PREDICT --> OUTPUT[(order_predictions)]
    JOB --> AUDIT[(batch_runs<br/>logs and summary)]
    PREDICT --> AUDIT
```

---

## 🔑 Key Design Decisions

| Decision                                                                       | Why                                                                                     |
| ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| Preprocessing + model saved as **one** scikit-learn `Pipeline`                 | Training and prediction use identical transformations; no retraining at prediction time |
| Predictions keyed by `(order_id, model_version)` with `ON CONFLICT DO NOTHING` | Rerunning a batch cannot create duplicates; new model versions coexist with old results |
| Prediction, rejection and success-status writes share a transaction             | A failed prediction write does not leave a partial set of results                       |
| **Time-based** train/evaluation split                                          | Mirrors real use: train on the past, predict the future                                 |
| Feature selection is intended to use purchase-time information                 | Post-purchase delivery outcomes must not be used to predict the outcome                 |
| Rejected rows stored with a reason                                             | Bad data is visible and auditable, never silently dropped                               |
| Unseen categories handled by the pipeline                                      | New product categories do not break a batch                                             |

---

## 📁 Repository Structure

```
late-delivery-batch-predictor/
├── config/config.yaml           # non-secret settings (dates, paths)
├── sql/                         # table definitions and queries, numbered
├── src/batch_predictor/         # config, db, load_raw, features, validate, pipeline,
│                                #   train, evaluate, predict, summary, cli, logging_setup
├── scripts/                     # scheduler, bad-row, completion-check and diagram scripts
├── tests/unit/  tests/integration/
├── notebooks/                   # exploration only
├── outputs/figures/             # project figures, including the architecture diagram
├── models/  logs/  reports/     # generated artifacts (gitignored)
├── docs/                        # project brief, schema, operations, limitations and troubleshooting
├── docker-compose.yml           # local PostgreSQL
├── pyproject.toml  requirements.txt  .env.example
└── README.md
```

---

## 🛠️ Setup

```bash
git clone https://github.com/hexsyro/late-delivery-batch-predictor
cd late-delivery-batch-predictor
python -m venv .venv
```

Activate the environment, install the project, and create the local environment file:

```bash
# macOS / Linux
source .venv/bin/activate
cp .env.example .env
python -m pip install -e ".[dev]"
```

On Windows PowerShell, activate and copy the environment file with:

```powershell
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
python -m pip install -e ".[dev]"
```

Edit `.env` and set `DATABASE_URL`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` consistently. `TEST_DATABASE_URL` should point to a separate test database and is only needed for integration tests. Start PostgreSQL:

```bash
docker compose up -d
```

Create the tables by applying `sql/01_create_tables.sql` followed by `sql/02_create_prediction_tables.sql`. See [docs/OPERATIONS.md](docs/OPERATIONS.md) for database setup details. Create `data/raw/`, download the Olist CSV files listed in **Data** into it, then load them with the CLI.

---

## 🚀 Usage

```bash
batch-predictor load-data                                   # load CSVs into PostgreSQL (idempotent)
batch-predictor train                                       # train, compare with baseline, save pipeline
batch-predictor predict --start 2018-07-01 --end 2018-07-08 # score [start, end)
batch-predictor predict --next                              # score the next unprocessed window (scheduler)
batch-predictor predict --start 2018-07-01 --end 2018-07-08 --force # overwrite this model's results
batch-predictor summary --run_id 37                         # print and save a run summary
```

The prediction window is based on order purchase time and includes the start timestamp but excludes the end timestamp. Training saves the model under `models/` and its metadata beside it; prediction requires both files.

---

## Scheduling

The batch job can be scheduled to process the next configured window. The first window starts at `batches.first_batch_start`; later windows start at the last successful window's end and use `batches.window_days`. Processing stops when the next full window would reach or pass `batches.batch_end`.

Before scheduling, make sure PostgreSQL is running, `.env` contains `DATABASE_URL`, the model and metadata files exist in `models/`, and the package is installed in `.venv`.

### Linux/macOS (cron)

Update `PROJECT_DIR` and `VENV_DIR` in `scripts/run_scheduled_batch.sh` so they contain absolute paths for this checkout. Then install and enable the wrapper:

```bash
chmod +x scripts/run_scheduled_batch.sh
crontab -e
```

Add a line such as this to run daily at 02:00:

```cron
0 2 * * * /absolute/path/to/late-delivery-batch-predictor/scripts/run_scheduled_batch.sh
```

The wrapper changes to the project directory, activates the virtual environment, runs `batch-predictor predict --next`, and appends output to `logs/cron.log`.

Test and review it with:

```bash
./scripts/run_scheduled_batch.sh
tail -n 20 logs/cron.log
```

### Windows (Task Scheduler)

Create a `.bat` wrapper outside the repository or in a private local location, for example:

```bat
@echo off
cd /d C:\absolute\path\to\late-delivery-batch-predictor
call .venv\Scripts\activate.bat
batch-predictor predict --next >> logs\cron.log 2>&1
```

In **Task Scheduler**, create a task that runs the `.bat` file with:

- **Trigger:** the desired schedule, such as daily at 02:00
- **Action:** start the `.bat` wrapper
- **Start in:** the project directory
- **Run whether user is logged on or not:** use an account with access to PostgreSQL, the virtual environment and project files

Use absolute paths because scheduled jobs have a minimal environment. The host must be running and PostgreSQL must be reachable at the scheduled time.

### Monitoring scheduled runs

- Use `logs/batch.log` for application-level batch events.
- Use `logs/cron.log` for wrapper and scheduler output.
- Use `batch-predictor summary --run_id <id>` or query `batch_runs` to verify status and row counts.
- Rerunning the same successful window and model version is a no-op unless `--force` is specified.

---

## 🗄️ Database Tables

| Table                                                                                                         | Purpose                                                                                              |
| ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `orders`, `order_items`, `customers`, `sellers`, `products`, `order_payments`, `product_category_translation` | Raw input data                                                                                       |
| `order_predictions`                                                                                           | Output; primary key `(order_id, model_version)`; stores probability, label, `predicted_at`, `run_id` |
| `batch_runs`                                                                                                  | One row per run: window, model version, status, row counts, timings, error message                   |
| `rejected_records`                                                                                            | Rows that failed validation, with the reason                                                         |

Full column definitions: `docs/SCHEMA.md`.

---

## ✅ Testing

```bash
pytest -q tests/unit           # unit tests (no database needed)
pytest -q -m integration       # database-to-prediction tests (needs TEST_DATABASE_URL)
```

The integration tests use `TEST_DATABASE_URL`; point it at a disposable database separate from `DATABASE_URL`, because the fixture recreates the project tables there. Tests cover validation, feature helpers, unseen categories, missing values, and batch reruns.

---

## 📈 Results

| Model                  | ROC-AUC | PR-AUC | Recall @ 0.50 threshold |
| ---------------------- | ------- | ------ | ----------------------- |
| Baseline (class prior) | 0.5000  | —      | —                       |
| Scikit-learn pipeline  | 0.7188  | 0.2877 | 0.0000                  |

Recorded model: `v1`, trained 15 December 2026. Training window: 15 September 2016–28 February 2018 (57,317 rows); evaluation window: 1 March–30 April 2018 (13,801 rows). Late-delivery prevalence (train / evaluation): 8.79% / 13.65%. The class-prior baseline was evaluated for ROC-AUC only; dashes mean that a metric was not recorded.

The pipeline's recall at the current 0.50 classification threshold was 0.0000, so it did not flag any late orders in this evaluation. Despite its ranking metrics, this threshold is not suitable for operational use without threshold selection and further validation.

Recorded batch example: run `37`, window `[2018-07-01, 2018-07-08)`, succeeded with 1,235 valid rows and no rejected rows. Its prediction and database-write stage took approximately 2.46 seconds.

---

## ⚠️ Limitations

See [docs/LIMITATIONS.md](docs/LIMITATIONS.md). This is a historical replay of one Brazilian marketplace, not a live delivery service. Results cover a single evaluation period and are not guarantees of future performance. The late class is imbalanced, and the current 0.50 threshold produced zero recall in the recorded evaluation. The recorded `v1` metadata also lists `order_id`, `customer_id`, and `order_status` as categorical model inputs; IDs do not generalize to unseen orders, and status may not be known at purchase time. Exclude these inputs, retrain, and re-evaluate before operational use. The project does not provide distributed processing, high availability, streaming, automated retraining, or drift monitoring.

---

## 📄 Data

This project uses the [Brazilian E-Commerce Public Dataset by Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), which contains approximately 100,000 orders. The loader expects these CSVs in `data/raw/`:

- `olist_customers_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_products_dataset.csv`
- `product_category_name_translation.csv`
- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_order_payments_dataset.csv`

Reviews and geolocation data are not loaded. The dataset is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); review the terms before using or redistributing the data. Dataset files are not included in this repository.

---

## 🧰 Skills Demonstrated

| Area                 | Skills                                                                                                      |
| -------------------- | ----------------------------------------------------------------------------------------------------------- |
| SQL & databases      | PostgreSQL schema design, primary/unique keys, joins, aggregations, CTEs, transactions, idempotent writes   |
| ML pipelines         | `Pipeline` + `ColumnTransformer`, missing values, unseen categories, save/reload, no-retrain inference      |
| Software engineering | Modular `src/` layout, CLI entry points, configuration, environment variables, dependency management |
| Reliability          | Input validation, structured logging, run summaries, safe reruns, scheduled execution                       |
| Testing              | pytest unit and integration tests                                                                           |
| Documentation        | Operating guide, schema reference, limitations, troubleshooting                                             |

---

## 🔭 Possible Extensions

- Calibrate probabilities and choose the alert threshold from a cost trade-off
- Compare live predictions with actual outcomes as deliveries complete
- Containerise the job and run it from a Docker-based scheduler
