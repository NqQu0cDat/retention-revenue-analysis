"""Phân tích doanh thu thực nhận (delivered) và tỷ lệ hủy (canceled/unavailable)."""
import logging

import pandas as pd

from src.config import CANCEL_STATUSES, DELIVERED_STATUS, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)

PURCHASE_COL = "order_purchase_timestamp"


def compute_revenue(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Doanh thu theo tháng x category x bang, CHỈ trên đơn delivered.

    - product_revenue = tổng price, freight_revenue = tổng freight_value,
      total_revenue = hai khoản cộng lại (cùng định nghĩa Monetary trong rfm.py).
    - orders / customers đếm duy nhất (master có grain theo sản phẩm nên không đếm dòng).
    """
    df = orders_master[orders_master["order_status"] == DELIVERED_STATUS].copy()
    df["order_month"] = df[PURCHASE_COL].dt.to_period("M").astype(str)

    result = (
        df.groupby(["order_month", "product_category_name_english", "customer_state"],
                   dropna=False)
        .agg(
            product_revenue=("price", "sum"),
            freight_revenue=("freight_value", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
            items=("order_item_id", "count"),
        )
        .reset_index()
    )
    result["total_revenue"] = result["product_revenue"] + result["freight_revenue"]
    result[["product_revenue", "freight_revenue", "total_revenue"]] = result[
        ["product_revenue", "freight_revenue", "total_revenue"]
    ].round(2)
    return result


def compute_cancel_rate(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ hủy theo tháng, tách riêng canceled và unavailable.

    Tính trên TẤT CẢ đơn (mẫu số = tổng đơn trong tháng), mỗi đơn đếm một lần.
    Các đơn này không bao giờ được cộng vào doanh thu.
    """
    orders = orders_master.drop_duplicates(subset=["order_id"]).copy()
    orders["order_month"] = orders[PURCHASE_COL].dt.to_period("M").astype(str)

    counts = (
        orders.groupby("order_month")
        .agg(
            total_orders=("order_id", "count"),
            delivered_orders=("order_status", lambda s: (s == DELIVERED_STATUS).sum()),
            **{
                f"{status}_orders": ("order_status", lambda s, st=status: (s == st).sum())
                for status in CANCEL_STATUSES
            },
        )
        .reset_index()
    )
    for status in CANCEL_STATUSES:
        counts[f"{status}_rate"] = (counts[f"{status}_orders"] / counts["total_orders"]).round(4)
    return counts


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv", parse_dates=[PURCHASE_COL])
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])

    revenue = compute_revenue(df)
    cancel = compute_cancel_rate(df)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    revenue.to_csv(PROCESSED_DIR / "revenue.csv", index=False)
    cancel.to_csv(PROCESSED_DIR / "cancel_rate.csv", index=False)

    logger.info("Tổng doanh thu delivered: %.2f", revenue["total_revenue"].sum())
    top = (
        revenue.groupby("product_category_name_english")["total_revenue"].sum()
        .sort_values(ascending=False).head(5)
    )
    logger.info("Top 5 category:\n%s", top)
    total = cancel[["total_orders", *[f"{s}_orders" for s in CANCEL_STATUSES]]].sum()
    for s in CANCEL_STATUSES:
        logger.info("Tỷ lệ %s toàn kỳ: %.2f%%", s, 100 * total[f"{s}_orders"] / total["total_orders"])


if __name__ == "__main__":
    main()
