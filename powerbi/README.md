# Power BI Dashboard

> Đang cập nhật. File `Olist_Dashboard.pbix` sẽ được thêm sau khi hoàn thành phân tích.

## Nguồn dữ liệu
CSV trong `data_export/` (sinh bởi `python -m src.export_for_powerbi`).

## Trang dashboard (dự kiến)
1. Overview: doanh thu, số đơn, số khách, AOV
2. Retention / Cohort
3. RFM Segmentation
4. Revenue Optimization & Cancel Rate

## Measure DAX chính (dự kiến)
- **Revenue**: chỉ tính đơn có `order_status = "delivered"`.
- **Retention Rate**: tính theo `customer_unique_id`.
