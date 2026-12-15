"""Unit tests for input validation rules."""
import pytest
import pandas as pd
from src.batch_predictor.validate import validate


GOOD = {
    "order_id": "o1",
    "order_purchase_timestamp": "2018-04-01 10:00:00",
    "customer_state": "SP",
    "total_price": 10.0,
    "total_freight": 2.0,
    "total_weight_g": 500.0,
}


def row(**overrides):
    """One valid order, with any fields replaced."""
    return {**GOOD, **overrides}

def frame(*rows):
    """Build a DataFrame from several row dictionaries."""
    return pd.DataFrame(list(rows))


def test_valid_row_passes():
    valid, rejected = validate(frame(row()))
    assert len(valid) == 1
    assert len(rejected) == 0


def test_missing_required_column_raises():
    df = frame(row()).drop(columns=["customer_state"])
    with pytest.raises(ValueError, match="customer_state"):
        validate(df)


def test_null_order_id_rejected():
    valid, rejected = validate(frame(row(order_id=None)))
    assert len(valid) == 0
    assert "order_id" in rejected.iloc[0]["reason"]


def test_null_timestamp_rejected():
    _, rejected = validate(frame(row(order_purchase_timestamp=None)))
    assert "order_purchase_timestamp" in rejected.iloc[0]["reason"]


def test_unparseable_timestamp_rejected():
    _, rejected = validate(frame(row(order_purchase_timestamp="not a date")))
    assert len(rejected) == 1
    assert "order_purchase_timestamp" in rejected.iloc[0]["reason"]


def test_null_state_reported_as_null_not_invalid():
    _, rejected = validate(frame(row(customer_state=None)))
    assert "Null" in rejected.iloc[0]["reason"]


def test_invalid_state_rejected():
    _, rejected = validate(frame(row(customer_state="XX")))
    assert rejected.iloc[0]["reason"] == "Invalid customer_state values found."


@pytest.mark.parametrize("column", ["total_price", "total_freight", "total_weight_g"])
def test_negative_numbers_rejected(column):
    _, rejected = validate(frame(row(**{column: -1.0})))
    assert len(rejected) == 1
    assert column in rejected.iloc[0]["reason"]


def test_missing_number_is_not_rejected():
    valid, rejected = validate(frame(row(total_weight_g=None)))
    assert len(valid) == 1
    assert len(rejected) == 0


def test_row_failing_two_rules_appears_once_with_first_reason():
    df = frame(row(customer_state=None, total_price=-5.0))
    _, rejected = validate(df)
    assert len(rejected) == 1
    assert "customer_state" in rejected.iloc[0]["reason"]


def test_good_rows_survive_next_to_bad_rows():
    df = frame(
        row(order_id="good1"),
        row(order_id="bad1", customer_state="XX"),
        row(order_id="good2"),
        row(order_id="bad2", total_price=-1.0),
    )
    valid, rejected = validate(df)
    assert sorted(valid["order_id"]) == ["good1", "good2"]
    assert sorted(rejected["order_id"]) == ["bad1", "bad2"]


def test_every_row_is_either_valid_or_rejected():
    df = frame(row(order_id="a"), row(order_id="b", customer_state="XX"), row(order_id="c"))
    valid, rejected = validate(df)
    assert len(valid) + len(rejected) == len(df)


def test_rejected_has_expected_columns_when_empty():
    _, rejected = validate(frame(row()))
    assert list(rejected.columns) == ["order_id", "reason"]


def test_input_dataframe_is_not_modified():
    df = frame(row())
    before = df.copy()
    validate(df)
    pd.testing.assert_frame_equal(df, before)