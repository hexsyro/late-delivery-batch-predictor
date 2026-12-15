from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd

from src.batch_predictor import predict


def setup_main(monkeypatch, settings):
    engine = object()
    monkeypatch.setattr(predict, "setup_logging", lambda: None)
    monkeypatch.setattr(predict, "load_settings", lambda: settings)
    monkeypatch.setattr(predict, "get_engine", lambda _: engine)
    return engine


def test_next_processes_only_the_next_window(monkeypatch):
    settings = SimpleNamespace(config={"batches": {
        "first_batch_start": "2018-05-01",
        "window_days": 7,
        "batch_end": "2018-10-17",
    }})
    engine = setup_main(monkeypatch, settings)
    start = pd.Timestamp("2018-05-01")
    end = pd.Timestamp("2018-05-08")

    monkeypatch.setattr(predict, "next_window", lambda *_: (start, end))
    run_batch = Mock()
    monkeypatch.setattr(predict, "run_batch", run_batch)

    predict.main(None, None, False, True)

    run_batch.assert_called_once_with(engine, settings, start, end, force=True)


def test_next_does_not_run_window_at_or_after_batch_end(monkeypatch):
    settings = SimpleNamespace(config={"batches": {
        "first_batch_start": "2018-05-01",
        "window_days": 7,
        "batch_end": "2018-05-08",
    }})
    setup_main(monkeypatch, settings)
    start = pd.Timestamp("2018-05-01")
    end = pd.Timestamp("2018-05-08")
    monkeypatch.setattr(predict, "next_window", lambda *_: (start, end))
    run_batch = Mock()
    monkeypatch.setattr(predict, "run_batch", run_batch)

    predict.main(None, None, False, True)

    run_batch.assert_not_called()
