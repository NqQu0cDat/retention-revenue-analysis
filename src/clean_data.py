"""Làm sạch dữ liệu và build bảng orders_master (gắn customer_unique_id vào đơn hàng)."""
import logging

import pandas as pd

from src.config import CUSTOMER_KEY, INTERIM_DIR
from src.data_quality import run_quality_checks
from src.load_data import load_raw_tables

logger = logging.getLogger(__name__)

# Các cột ngày trong bảng orders cần ép về datetime
DATE_COLS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def build_orders_master(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Join orders + customers + order_items + products thành bảng orders_master.

    Grain: 1 dòng = 1 sản phẩm trong 1 đơn hàng (order_id + order_item_id).
    - Dùng left join từ orders để GIỮ các đơn canceled/unavailable (không có item),
      phục vụ phân tích tỷ lệ hủy. Với các đơn này price/freight_value sẽ là NaN.
    - Không join order_payments để tránh nhân dòng (1 đơn có nhiều lần thanh toán).
    - customer_unique_id lấy qua customers (customer_id -> customer_unique_id).
    """
    orders = tables["orders"].copy()
    for col in DATE_COLS:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    # customers: customer_id là khóa chính nên join không làm nhân dòng
    customers = tables["customers"][
        ["customer_id", CUSTOMER_KEY, "customer_city", "customer_state"]
    ]

    # products + bản dịch tên category sang tiếng Anh; không có bản dịch thì giữ tên gốc
    products = tables["products"][["product_id", "product_category_name"]].merge(
        tables["category_translation"], on="product_category_name", how="left"
    )
    products["product_category_name_english"] = products[
        "product_category_name_english"
    ].fillna(products["product_category_name"])
    products = products[["product_id", "product_category_name_english"]]

    items = tables["order_items"][
        ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"]
    ]

    master = (
        orders.merge(customers, on="customer_id", how="left", validate="m:1")
        .merge(items, on="order_id", how="left", validate="1:m")
        .merge(products, on="product_id", how="left", validate="m:1")
    )

    n_missing = int(master[CUSTOMER_KEY].isna().sum())
    if n_missing:
        logger.warning("%d dòng không map được %s", n_missing, CUSTOMER_KEY)
    return master


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    tables = load_raw_tables()
    master = build_orders_master(tables)
    report = run_quality_checks(master, "orders_master", ["order_id", "order_item_id"])
    logger.info("orders_master: %s", report)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    master.to_csv(INTERIM_DIR / "orders_master.csv", index=False)


if __name__ == "__main__":
    main()
