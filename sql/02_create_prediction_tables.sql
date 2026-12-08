-- Prediction, run-history and rejected-record tables.
-- batch_runs comes first because the other two tables reference it.

CREATE TABLE IF NOT EXISTS batch_runs (
    run_id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    window_start    TIMESTAMP   NOT NULL,
    window_end      TIMESTAMP   NOT NULL,
    model_version   TEXT,
    status          TEXT        NOT NULL DEFAULT 'running'
                    CHECK (status IN ('running', 'succeeded', 'failed')),
    rows_read       INTEGER,
    rows_valid      INTEGER,
    rows_rejected   INTEGER,
    rows_written    INTEGER,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    error_message   TEXT,
    CHECK (window_end > window_start)
);

CREATE TABLE IF NOT EXISTS order_predictions (
    order_id          TEXT             NOT NULL REFERENCES orders (order_id),
    model_version     TEXT             NOT NULL,
    predicted_proba   DOUBLE PRECISION NOT NULL CHECK (predicted_proba BETWEEN 0 AND 1),
    predicted_label   SMALLINT         NOT NULL CHECK (predicted_label IN (0, 1)),
    predicted_at      TIMESTAMPTZ      NOT NULL,
    run_id            INTEGER          NOT NULL REFERENCES batch_runs (run_id),
    PRIMARY KEY (order_id, model_version)
);

CREATE TABLE IF NOT EXISTS rejected_records (
    rejected_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id        INTEGER     NOT NULL REFERENCES batch_runs (run_id),
    order_id      TEXT             NOT NULL REFERENCES orders (order_id),
    reason        TEXT        NOT NULL,
    rejected_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_predictions_run_id ON order_predictions (run_id);
CREATE INDEX IF NOT EXISTS idx_rejected_run_id    ON rejected_records (run_id);