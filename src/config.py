"""Cấu hình và hằng số dùng chung cho toàn dự án."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
INTERIM_DIR = ROOT_DIR / "data" / "interim"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
POWERBI_EXPORT_DIR = ROOT_DIR / "powerbi" / "data_export"

# Khóa định danh khách hàng duy nhất (KHÔNG dùng customer_id cho Retention/RFM)
CUSTOMER_KEY = "customer_unique_id"

# Trạng thái đơn hàng
DELIVERED_STATUS = "delivered"
CANCEL_STATUSES = ("canceled", "unavailable")

# Tên file CSV gốc của Olist
RAW_FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# Khóa chính của từng bảng (dùng cho kiểm tra trùng lặp)
PRIMARY_KEYS = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
}

DELIVERY_DATE_COL = "order_delivered_customer_date"
NON_NEGATIVE_COLS = ["price", "freight_value"]
