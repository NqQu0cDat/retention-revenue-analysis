# Data Dictionary (Olist)

| Bảng | Khóa chính | Ghi chú |
|---|---|---|
| customers | `customer_id` | `customer_id` sinh mới theo mỗi đơn; dùng `customer_unique_id` để định danh khách |
| orders | `order_id` | `order_status`, các cột ngày (`order_delivered_customer_date` có thể null) |
| order_items | `order_id` + `order_item_id` | `price`, `freight_value` phải >= 0 |
| order_payments | `order_id` + `payment_sequential` | |
| order_reviews | `review_id` | |
| products | `product_id` | |
| sellers | `seller_id` | |
| geolocation | — | |
| category_translation | `product_category_name` | Dịch sang tiếng Anh |

TODO: bổ sung mô tả chi tiết từng cột sau khi EDA.
