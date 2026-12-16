"""Phân khúc khách hàng RFM theo customer_unique_id (chỉ tính đơn delivered)."""
import logging

import numpy as np
import pandas as pd

from src.config import CUSTOMER_KEY, DELIVERED_STATUS, INTERIM_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)

PURCHASE_COL = "order_purchase_timestamp"


def _quantile_score(series: pd.Series, ascending: bool = True) -> pd.Series:
    """Chấm điểm 1-5 theo quantile. Dùng rank(method='first') để tránh lỗi khi
    nhiều giá trị trùng nhau làm ranh giới các bin bị lặp."""
    ranked = series.rank(method="first", ascending=ascending)
    return pd.qcut(ranked, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def compute_rfm(orders_master: pd.DataFrame) -> pd.DataFrame:
    """Tính Recency, Frequency, Monetary cho mỗi customer_unique_id.

    - Chỉ tính đơn delivered.
    - Recency: số ngày từ đơn gần nhất đến mốc (ngày mua cuối cùng của dataset + 1).
    - Frequency: số đơn hàng duy nhất.
    - Monetary: tổng price + freight_value của các đơn (số tiền khách đã chi).
    - Điểm R, M chấm 1-5 theo quantile. Điểm F chấm theo ngưỡng cố định vì ~97% khách
      chỉ mua 1 lần, chia quantile sẽ không có ý nghĩa: 1 đơn=1, 2 đơn=3, từ 3 đơn=5.
    """
    df = orders_master[orders_master["order_status"] == DELIVERED_STATUS]
    snapshot_date = df[PURCHASE_COL].max().normalize() + pd.Timedelta(days=1)

    # Gộp về cấp đơn hàng trước (master có grain theo sản phẩm)
    order_level = df.groupby([CUSTOMER_KEY, "order_id"], as_index=False).agg(
        purchase_ts=(PURCHASE_COL, "first"),
        order_value=("price", "sum"),
        freight=("freight_value", "sum"),
    )
    order_level["order_value"] += order_level["freight"]

    rfm = order_level.groupby(CUSTOMER_KEY).agg(
        last_purchase=("purchase_ts", "max"),
        frequency=("order_id", "nunique"),
        monetary=("order_value", "sum"),
    )
    rfm["recency"] = (snapshot_date - rfm["last_purchase"].dt.normalize()).dt.days
    rfm["monetary"] = rfm["monetary"].round(2)

    # Recency càng nhỏ càng tốt nên chấm ngược (ascending=False)
    rfm["r_score"] = _quantile_score(rfm["recency"], ascending=False)
    rfm["m_score"] = _quantile_score(rfm["monetary"])
    rfm["f_score"] = np.select([rfm["frequency"] >= 3, rfm["frequency"] == 2], [5, 3], default=1)

    r, f, m = rfm["r_score"], rfm["f_score"], rfm["m_score"]
    rfm["segment"] = np.select(
        [
            (r >= 4) & (f >= 3),
            f >= 3,
            (r >= 4) & (f == 1),
            (r <= 2) & (m >= 4),
            r <= 2,
        ],
        ["Champions", "Loyal", "New Customers", "At Risk (High Value)", "Lost"],
        default="Need Attention",
    )
    return rfm.reset_index().drop(columns="last_purchase")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    df = pd.read_csv(INTERIM_DIR / "orders_master.csv", parse_dates=[PURCHASE_COL])
    run_quality_checks(df, "orders_master", ["order_id", "order_item_id"])
    assert CUSTOMER_KEY in df.columns

    rfm = compute_rfm(df)
    run_quality_checks(rfm, "rfm", [CUSTOMER_KEY])
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    rfm.to_csv(PROCESSED_DIR / "rfm.csv", index=False)

    summary = rfm.groupby("segment").agg(
        customers=(CUSTOMER_KEY, "count"), revenue=("monetary", "sum")
    )
    summary["revenue_share"] = (summary["revenue"] / summary["revenue"].sum()).round(3)
    logger.info("Tóm tắt phân khúc:\n%s", summary.sort_values("revenue", ascending=False))


if __name__ == "__main__":
    main()
