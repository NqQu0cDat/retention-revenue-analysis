"""Phân tích cohort và retention theo customer_unique_id (KHÔNG dùng customer_id)."""
import logging

import pandas as pd

from src.config import CUSTOMER_KEY, DELIVERED_STATUS, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)

PURCHASE_COL = "order_purchase_timestamp"


def build_cohort_retention(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tính retention theo cohort tháng mua đầu tiên của mỗi customer_unique_id.

    Trả về bảng dạng long (thân thiện với Power BI), mỗi dòng là 1 cặp (cohort, period):
    cohort_month, period, cohort_size, active_customers, retention_rate.
    - period = số tháng kể từ tháng mua đầu tiên (period 0 luôn là 100%).
    - Chỉ tính đơn delivered, để đơn hủy/chưa giao không bị coi là một lần mua thành công.
    """
    orders = orders_master[orders_master["order_status"] == DELIVERED_STATUS]

    # master có grain theo sản phẩm, nên gộp về cấp đơn hàng để 1 đơn chỉ đếm 1 lần
    orders = orders.drop_duplicates(subset=["order_id"])[[CUSTOMER_KEY, PURCHASE_COL]]
    orders["order_month"] = orders[PURCHASE_COL].dt.to_period("M")

    # Cohort = tháng của đơn đầu tiên của từng khách
    orders["cohort_month"] = orders.groupby(CUSTOMER_KEY)["order_month"].transform("min")
    # Chênh lệch tháng giữa tháng mua và tháng cohort (kiểu Period trừ nhau ra số tháng)
    orders["period"] = (orders["order_month"] - orders["cohort_month"]).apply(lambda m: m.n)

    # Đếm khách duy nhất hoạt động trong từng (cohort, period)
    active = (
        orders.groupby(["cohort_month", "period"])[CUSTOMER_KEY]
        .nunique()
        .rename("active_customers")
        .reset_index()
    )
    cohort_size = (
        active[active["period"] == 0].set_index("cohort_month")["active_customers"]
    )
    active["cohort_size"] = active["cohort_month"].map(cohort_size)
    active["retention_rate"] = (active["active_customers"] / active["cohort_size"]).round(4)
    active["cohort_month"] = active["cohort_month"].astype(str)
    return active[
        ["cohort_month", "period", "cohort_size", "active_customers", "retention_rate"]
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv", parse_dates=[PURCHASE_COL])
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])
    assert CUSTOMER_KEY in df.columns

    result = build_cohort_retention(df)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(PROCESSED_DIR / "cohort_retention.csv", index=False)

    # Retention gộp có trọng số theo quy mô cohort (không dùng trung bình đơn giản
    # vì các cohort rất nhỏ như 2016-09, 2016-12 làm méo kết quả)
    total_size = result[result["period"] == 0]["cohort_size"].sum()
    weighted = result.groupby("period")["active_customers"].sum() / total_size
    logger.info("Retention gộp theo period:\n%s", weighted.head(7).round(4))


if __name__ == "__main__":
    main()
