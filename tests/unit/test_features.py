"""Unit tests for feature helpers."""
import pandas as pd
import pytest

from src.batch_predictor.features import split_train_eval


TRAIN_END = pd.Timestamp("2018-03-01")
EVAL_END = pd.Timestamp("2018-04-01")


def order(order_id, ts, status="delivered", is_late=0):
    """One order row, with sensible defaults."""
    return {
        "order_id": order_id,
        "order_purchase_timestamp": pd.Timestamp(ts),
        "order_status": status,
        "is_late": is_late,
    }


def frame(*rows):
    return pd.DataFrame(list(rows))


def split(*rows):
    return split_train_eval(frame(*rows), TRAIN_END, EVAL_END)


def test_orders_go_to_the_right_side_of_the_cutoff():
    train, evaluation = split(
        order("a", "2018-02-10"),
        order("b", "2018-03-10"),
    )
    assert train["order_id"].tolist() == ["a"]
    assert evaluation["order_id"].tolist() == ["b"]


def test_train_end_is_exclusive_for_train_and_inclusive_for_eval():
    train, evaluation = split(order("edge", "2018-03-01 00:00:00"))
    assert len(train) == 0
    assert evaluation["order_id"].tolist() == ["edge"]


def test_eval_end_is_exclusive():
    train, evaluation = split(order("edge", "2018-04-01 00:00:00"))
    assert len(train) == 0
    assert len(evaluation) == 0


def test_orders_after_eval_end_are_dropped():
    train, evaluation = split(order("late", "2018-06-01"))
    assert len(train) == 0
    assert len(evaluation) == 0


def test_undelivered_orders_are_excluded():
    train, evaluation = split(
        order("ok", "2018-02-10"),
        order("canceled", "2018-02-11", status="canceled"),
        order("shipped", "2018-03-11", status="shipped"),
    )
    assert train["order_id"].tolist() == ["ok"]
    assert len(evaluation) == 0


def test_rows_without_a_label_are_excluded():
    train, _ = split(
        order("ok", "2018-02-10"),
        order("nolabel", "2018-02-11", is_late=None),
    )
    assert train["order_id"].tolist() == ["ok"]


def test_label_is_integer_after_split():
    train, _ = split(order("a", "2018-02-10", is_late=1.0))
    assert pd.api.types.is_integer_dtype(train["is_late"])
    assert train.iloc[0]["is_late"] == 1


def test_output_is_sorted_by_time_without_shuffling():
    train, _ = split(
        order("c", "2018-02-20"),
        order("a", "2018-02-01"),
        order("b", "2018-02-10"),
    )
    assert train["order_id"].tolist() == ["a", "b", "c"]


def test_every_train_row_is_older_than_every_eval_row():
    train, evaluation = split(
        order("a", "2018-01-05"),
        order("b", "2018-02-28 23:59:59"),
        order("c", "2018-03-01"),
        order("d", "2018-03-30"),
    )
    assert train["order_purchase_timestamp"].max() < evaluation["order_purchase_timestamp"].min()


def test_no_order_is_in_both_sets():
    train, evaluation = split(
        order("a", "2018-02-01"),
        order("b", "2018-03-02"),
        order("c", "2018-03-20"),
    )
    assert set(train["order_id"]).isdisjoint(set(evaluation["order_id"]))


def test_index_is_reset():
    train, _ = split(
        order("x", "2018-02-01", status="canceled"),
        order("a", "2018-02-02"),
        order("b", "2018-02-03"),
    )
    assert train.index.tolist() == [0, 1]


def test_empty_input_gives_two_empty_frames():
    df = pd.DataFrame(columns=["order_id", "order_purchase_timestamp", "order_status", "is_late"])
    df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
    train, evaluation = split_train_eval(df, TRAIN_END, EVAL_END)
    assert len(train) == 0
    assert len(evaluation) == 0


def test_input_dataframe_is_not_modified():
    df = frame(order("b", "2018-02-10", is_late=1.0), order("a", "2018-02-01"))
    before = df.copy()
    split_train_eval(df, TRAIN_END, EVAL_END)
    pd.testing.assert_frame_equal(df, before)


def test_missing_column_raises_key_error():
    df = frame(order("a", "2018-02-01")).drop(columns=["order_status"])
    with pytest.raises(KeyError):
        split_train_eval(df, TRAIN_END, EVAL_END)