"""Phân tích cohort và retention theo customer_unique_id (KHÔNG dùng customer_id)."""
import logging

import pandas as pd

from src.config import CUSTOMER_KEY, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)


def build_cohort_retention(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tính ma trận retention theo tháng mua đầu tiên của mỗi customer_unique_id.

    TODO: cohort_month = tháng đơn đầu tiên, period = số tháng kể từ cohort.
    """
    raise NotImplementedError


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv")
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])
    assert CUSTOMER_KEY in df.columns
    build_cohort_retention(df).to_csv(PROCESSED_DIR / "cohort_retention.csv")


if __name__ == "__main__":
    main()
