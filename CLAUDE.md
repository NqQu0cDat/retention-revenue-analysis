# CLAUDE.md

## Tổng quan dự án
Dự án Data Analyst End-to-End: phân tích hành vi giữ chân khách hàng (Retention, RFM) và tối ưu doanh thu thương mại điện tử trên bộ dữ liệu **Brazilian E-Commerce Public Dataset by Olist** (Kaggle).

Luồng: `data/raw` (CSV Olist) → `src/` (làm sạch + phân tích bằng Python) → `data/processed` → `powerbi/` và `excel/` (dashboard) → `README.md` (trình bày cho nhà tuyển dụng/HR).

## Lệnh thường dùng
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.clean_data          # làm sạch + build orders_master
python -m src.retention           # cohort / retention
python -m src.rfm                 # phân khúc RFM
python -m src.revenue             # doanh thu và tỷ lệ hủy
python -m src.export_for_powerbi  # xuất CSV cho Power BI
pytest tests/
```

## Ngôn ngữ giao tiếp
- Luôn giải thích, phân tích và viết comment code phức tạp bằng **tiếng Việt**.
- Giữ nguyên **tiếng Anh** cho tên biến, hàm, bảng, cột và lệnh CLI.

## Quy tắc nghiệp vụ Olist (BẮT BUỘC)
1. **Định danh khách hàng**: luôn dùng `customer_unique_id`. Tuyệt đối KHÔNG dùng `customer_id` để tính Retention hay RFM, vì `customer_id` được sinh mới theo từng đơn hàng.
2. **Doanh thu thực nhận**: chỉ tính trên các đơn có `order_status == 'delivered'`. Khi phân tích tỷ lệ hủy, phải tách riêng đơn `canceled` và `unavailable`, không trộn vào doanh thu.
3. **Data Quality Check**: mọi script xử lý dữ liệu trong `src/` phải có bước kiểm tra chất lượng (dùng `src/data_quality.py`):
   - Trùng lặp khóa chính.
   - Giá trị null ở cột ngày giao hàng (`order_delivered_customer_date`).
   - Giá trị âm ở `price` / `freight_value`.

## Quy ước cấu trúc
- Code dùng chung nằm trong `src/`; notebook chỉ import từ `src/`, không viết lại logic.
- Hằng số (đường dẫn, trạng thái đơn, tên cột khóa) đặt trong `src/config.py`.
- Không sửa hay ghi đè `data/raw/`. `data/raw` và `data/interim` không commit.
- Ảnh dashboard đặt ở `assets/dashboard/` và được nhúng vào `README.md`; README viết cho HR đọc lướt.
