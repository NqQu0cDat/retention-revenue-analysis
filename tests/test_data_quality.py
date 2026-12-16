import pandas as pd

from src.data_quality import (
    check_duplicate_keys,
    check_negative_values,
    check_null_delivery_dates,
    run_quality_checks,
)


def test_duplicate_keys():
    df = pd.DataFrame({"order_id": ["a", "a", "b"]})
    assert check_duplicate_keys(df, ["order_id"]) == 1


def test_null_delivery_dates():
    df = pd.DataFrame({"order_delivered_customer_date": [None, "2018-01-01"]})
    assert check_null_delivery_dates(df) == 1


def test_negative_values():
    df = pd.DataFrame({"price": [-1.0, 5.0], "freight_value": [2.0, -3.0]})
    assert check_negative_values(df) == {"price": 1, "freight_value": 1}


def test_run_quality_checks_report():
    df = pd.DataFrame({"order_id": ["a", "a"], "price": [-1.0, 2.0]})
    report = run_quality_checks(df, "t", ["order_id"])
    assert report["duplicate_keys"] == 1 and report["negative_values"]["price"] == 1
