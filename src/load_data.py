"""Đọc 9 file CSV Olist từ data/raw thành các DataFrame."""
import logging

import pandas as pd

from src.config import PRIMARY_KEYS, RAW_DIR, RAW_FILES
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)


def load_raw_tables() -> dict[str, pd.DataFrame]:
    """Load toàn bộ bảng thô và chạy Data Quality Check cho từng bảng."""
    tables = {}
    for name, filename in RAW_FILES.items():
        tables[name] = pd.read_csv(RAW_DIR / filename)
        run_quality_checks(tables[name], name, PRIMARY_KEYS.get(name))
    return tables


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    tables = load_raw_tables()
    for name, df in tables.items():
        logger.info("%s: %d dòng", name, len(df))


if __name__ == "__main__":
    main()
