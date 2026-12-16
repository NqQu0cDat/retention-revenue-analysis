"""Xuất các bảng trong data/processed sang powerbi/data_export làm nguồn cho Power BI."""
import logging

import pandas as pd

from src.config import POWERBI_EXPORT_DIR, PROCESSED_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    POWERBI_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for path in PROCESSED_DIR.glob("*.csv"):
        df = pd.read_csv(path)
        run_quality_checks(df, path.stem)
        df.to_csv(POWERBI_EXPORT_DIR / path.name, index=False)
        logger.info("Đã xuất %s", path.name)


if __name__ == "__main__":
    main()
