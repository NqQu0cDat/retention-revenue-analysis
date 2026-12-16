"""Module kiểm tra chất lượng dữ liệu (Data Quality Check) dùng chung.

Mọi script trong src/ phải gọi run_quality_checks() sau khi load/biến đổi dữ liệu.
"""
import logging

import pandas as pd

from src.config import DELIVERY_DATE_COL, NON_NEGATIVE_COLS

logger = logging.getLogger(__name__)


def check_duplicate_keys(df: pd.DataFrame, key: list[str]) -> int:
    """Đếm số dòng trùng lặp theo khóa chính."""
    return int(df.duplicated(subset=key).sum())


def check_null_delivery_dates(df: pd.DataFrame, col: str = DELIVERY_DATE_COL) -> int:
    """Đếm số dòng null ở cột ngày giao hàng. Trả về 0 nếu bảng không có cột này."""
    if col not in df.columns:
        return 0
    return int(df[col].isna().sum())


def check_negative_values(df: pd.DataFrame, cols: list[str] = NON_NEGATIVE_COLS) -> dict[str, int]:
    """Đếm số giá trị âm ở các cột giá/phí ship (chỉ xét cột có trong bảng)."""
    return {c: int((df[c] < 0).sum()) for c in cols if c in df.columns}


def run_quality_checks(df: pd.DataFrame, name: str, key: list[str] | None = None) -> dict:
    """Chạy toàn bộ kiểm tra, ghi log cảnh báo và trả về báo cáo dạng dict."""
    report = {
        "table": name,
        "rows": len(df),
        "duplicate_keys": check_duplicate_keys(df, key) if key else None,
        "null_delivery_dates": check_null_delivery_dates(df),
        "negative_values": check_negative_values(df),
    }
    if report["duplicate_keys"]:
        logger.warning("[%s] %d dòng trùng khóa %s", name, report["duplicate_keys"], key)
    if report["null_delivery_dates"]:
        logger.warning("[%s] %d dòng null ở %s", name, report["null_delivery_dates"], DELIVERY_DATE_COL)
    for col, n in report["negative_values"].items():
        if n:
            logger.warning("[%s] %d giá trị âm ở cột %s", name, n, col)
    return report
