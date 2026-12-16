"""Phân tích doanh thu thực nhận (delivered) và tỷ lệ hủy (canceled/unavailable)."""
import logging

import pandas as pd

from src.config import CANCEL_STATUSES, DELIVERED_STATUS, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)


def compute_revenue(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Doanh thu theo tháng/category/vùng, CHỈ trên đơn delivered."""
    raise NotImplementedError


def compute_cancel_rate(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ hủy, tách riêng canceled và unavailable (không trộn vào doanh thu)."""
    raise NotImplementedError


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv")
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])
    compute_revenue(df).to_csv(PROCESSED_DIR / "revenue.csv", index=False)
    compute_cancel_rate(df).to_csv(PROCESSED_DIR / "cancel_rate.csv", index=False)


if __name__ == "__main__":
    main()
