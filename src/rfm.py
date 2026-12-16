"""Phân khúc khách hàng RFM theo customer_unique_id (chỉ tính đơn delivered)."""
import logging

import pandas as pd

from src.config import CUSTOMER_KEY, DELIVERED_STATUS, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)


def compute_rfm(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tính Recency, Frequency, Monetary cho mỗi customer_unique_id.

    TODO: lọc order_status == DELIVERED_STATUS, chấm điểm 1-5 theo quantile.
    """
    raise NotImplementedError


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv")
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])
    assert CUSTOMER_KEY in df.columns and DELIVERED_STATUS
    compute_rfm(df).to_csv(PROCESSED_DIR / "rfm.csv", index=False)


if __name__ == "__main__":
    main()
