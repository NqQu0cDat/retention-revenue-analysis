"""Làm sạch dữ liệu và build bảng orders_master (gắn customer_unique_id vào đơn hàng)."""
import logging

import pandas as pd

from src.config import INTERIM_DIR
from src.data_quality import run_quality_checks
from src.load_data import load_raw_tables

logger = logging.getLogger(__name__)


def build_orders_master(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Join orders + customers + order_items thành bảng orders_master.

    TODO: ép kiểu ngày, join qua customer_id để lấy customer_unique_id.
    """
    raise NotImplementedError


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    tables = load_raw_tables()
    master = build_orders_master(tables)
    run_quality_checks(master, "orders_master", ["order_id", "order_item_id"])
    master.to_csv(INTERIM_DIR / "orders_master.csv", index=False)


if __name__ == "__main__":
    main()
