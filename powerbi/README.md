# Power BI Dashboard

> Trạng thái: đang xây dựng. File `Olist_Dashboard.pbix` và ảnh chụp (`assets/dashboard/`) sẽ được thêm khi hoàn thành. Tài liệu dưới đây là đặc tả mô hình dữ liệu, measure DAX và bố cục các trang để dựng dashboard.

## 1. Nguồn dữ liệu

4 file CSV trong [data_export/](data_export/), sinh bởi `python -m src.export_for_powerbi` (từ `data/processed`). Tất cả đã qua Data Quality Check.

| File | Grain (1 dòng =) | Số dòng | Cột chính |
|---|---|---|---|
| `revenue.csv` | tháng x category x bang (chỉ đơn `delivered`) | 11.672 | `order_month`, `product_category_name_english`, `customer_state`, `product_revenue`, `freight_revenue`, `total_revenue`, `orders`, `customers`, `items` |
| `cohort_retention.csv` | cohort tháng x period | 219 | `cohort_month`, `period`, `cohort_size`, `active_customers`, `retention_rate` |
| `rfm.csv` | 1 khách (`customer_unique_id`) | 93.358 | `frequency`, `monetary`, `recency`, `r_score`, `f_score`, `m_score`, `segment` |
| `cancel_rate.csv` | tháng (tất cả đơn) | 25 | `total_orders`, `delivered_orders`, `canceled_orders`, `unavailable_orders`, `canceled_rate`, `unavailable_rate` |

Làm mới dữ liệu khi code thay đổi:
```bash
python -m src.clean_data && python -m src.retention && python -m src.rfm && python -m src.revenue
python -m src.export_for_powerbi
```
Sau đó chọn **Refresh** trong Power BI.

## 2. Mô hình dữ liệu

Các bảng có grain khác nhau nên dùng mô hình đơn giản: một bảng ngày dùng chung cho các bảng theo tháng, còn `rfm` đứng riêng.

```
Dim_Date (MonthStart) 1 ──< revenue[MonthStart]
                      1 ──< cancel_rate[MonthStart]
                      1 ──< cohort_retention[CohortMonthStart]   (quan hệ không hoạt động nếu cần lọc riêng)
rfm   (không quan hệ, phân tích riêng theo segment)
```

**Chuẩn bị trong Power Query**
- `order_month` / `cohort_month` là text dạng `YYYY-MM`. Thêm cột `MonthStart` kiểu Date: `Date.FromText([order_month] & "-01")`.
- `Dim_Date`: bảng ngày/tháng liên tục từ 2017-01 đến 2018-08, có cột `MonthStart`, `Year`, `MonthName`.
- Đặt `segment` trong `rfm` sắp xếp theo cột thứ tự tùy chọn: Champions, Loyal, New Customers, Need Attention, At Risk (High Value), Lost.

**Phạm vi thời gian nên hiển thị:** 2017-01 đến 2018-08 (đặt bộ lọc cấp trang/báo cáo). Các tháng 2016 và 2018-09 trở đi quá ít đơn, làm sai lệch tỷ lệ (ví dụ 2018-09 có 16 đơn, tỷ lệ hủy 94%).

## 3. Measure DAX

### Doanh thu (bảng `revenue`)
`revenue.csv` đã được lọc sẵn chỉ gồm đơn `delivered`, nên không cần thêm điều kiện trạng thái ở measure.
```dax
Revenue = SUM ( revenue[total_revenue] )
Product Revenue = SUM ( revenue[product_revenue] )
Freight Revenue = SUM ( revenue[freight_revenue] )
Freight % of Price = DIVIDE ( [Freight Revenue], [Product Revenue] )
Orders (approx) = SUM ( revenue[orders] )
AOV (approx) = DIVIDE ( [Revenue], [Orders (approx)] )
Revenue Share % =
DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALL ( revenue[product_category_name_english] ) ) )
Revenue YoY % =
VAR cur = [Revenue]
VAR prev = CALCULATE ( [Revenue], DATEADD ( Dim_Date[MonthStart], -1, YEAR ) )
RETURN DIVIDE ( cur - prev, prev )
```
> Lưu ý: `orders` và `customers` trong `revenue.csv` là số đếm duy nhất **trong từng nhóm**, nên cộng qua nhiều category/bang sẽ đếm trùng các đơn có nhiều category (tổng 97.276 so với 96.478 đơn thật, lệch khoảng 0,8%). Vì vậy `Orders` và `AOV` ở trên chỉ là xấp xỉ. Nếu cần chính xác tuyệt đối, hãy export thêm bảng cấp đơn hàng. Không dùng `SUM(customers)` để đếm khách.

### Retention (bảng `cohort_retention`)
`cohort_size` lặp lại ở mọi dòng của cùng một cohort, không được `SUM` trực tiếp. Dùng số khách ở period 0 làm kích thước cohort:
```dax
Cohort Size =
CALCULATE (
    SUM ( cohort_retention[active_customers] ),
    FILTER ( ALL ( cohort_retention[period] ), cohort_retention[period] = 0 )
)
Active Customers = SUM ( cohort_retention[active_customers] )
Retention Rate = DIVIDE ( [Active Customers], [Cohort Size] )   -- định dạng 0.00%
```
Dùng ma trận: hàng = `cohort_month`, cột = `period` (lọc 1 đến 12), giá trị = `Retention Rate`. Chỉ giữ cohort 2017-01 đến 2018-05. Đường tổng hợp cũng dùng `Retention Rate` theo `period` (đã tự có trọng số theo quy mô cohort).

### RFM (bảng `rfm`)
```dax
Customers = DISTINCTCOUNT ( rfm[customer_unique_id] )
Segment Revenue = SUM ( rfm[monetary] )
Customer Share % = DIVIDE ( [Customers], CALCULATE ( [Customers], ALL ( rfm[segment] ) ) )
Revenue Share % (RFM) =
DIVIDE ( [Segment Revenue], CALCULATE ( [Segment Revenue], ALL ( rfm[segment] ) ) )
Avg Recency (days) = AVERAGE ( rfm[recency] )
Avg Monetary = AVERAGE ( rfm[monetary] )
Repeat Customers % = DIVIDE ( CALCULATE ( [Customers], rfm[frequency] >= 2 ), [Customers] )
```
> `Repeat Customers %` tính cả khách có đơn thứ hai trong cùng ngày (nhiều khả năng là đơn tách khi thanh toán), nên cao hơn tỷ lệ quay lại thật sự (2,1%) (xem Key Insights trong [README chính](../README.md)).

### Đơn hủy (bảng `cancel_rate`)
Tính lại tỷ lệ từ số đếm để cộng gộp nhiều tháng cho đúng, không trung bình cột `*_rate`:
```dax
Canceled Rate = DIVIDE ( SUM ( cancel_rate[canceled_orders] ), SUM ( cancel_rate[total_orders] ) )
Unavailable Rate = DIVIDE ( SUM ( cancel_rate[unavailable_orders] ), SUM ( cancel_rate[total_orders] ) )
```

## 4. Bố cục các trang

| Trang | Nội dung | Measure/Cột chính |
|---|---|---|
| **1. Overview** | Thẻ KPI: Revenue, Orders, AOV, Customers; đường doanh thu theo tháng; top 10 category; bản đồ/cột doanh thu theo bang; slicer năm và bang | `Revenue`, `Orders (approx)`, `AOV (approx)`, `Revenue YoY %` |
| **2. Retention** | Ma trận cohort (heatmap), cột retention gộp theo `period`, thẻ "tỷ lệ quay lại" | `Retention Rate`, `Cohort Size` |
| **3. RFM** | Cột số khách và tỷ trọng doanh thu theo segment, bảng tóm tắt segment, scatter Recency x Monetary | `Customers`, `Revenue Share % (RFM)`, `Avg Recency`, `Avg Monetary` |
| **4. Revenue Optimization** | Pareto category, tăng trưởng category, Freight % theo bang, tỷ lệ hủy theo tháng (canceled và unavailable tách riêng) | `Freight % of Price`, `Revenue Share %`, `Canceled Rate`, `Unavailable Rate` |

Gợi ý thiết kế: dùng một bảng màu nhất quán (mỗi segment một màu cố định), tiêu đề trang nêu kết luận thay vì tên biểu đồ (ví dụ "66% doanh thu đến từ khách mua một lần"), và ghi chú định nghĩa doanh thu ở chân trang.

## 5. Kiểm tra đối chiếu

Sau khi dựng, các con số tổng phải khớp với kết quả Python:

| Chỉ số | Giá trị đúng |
|---|---|
| Tổng `Revenue` (2016-09 đến 2018-10) | 15.419.773,75 |
| Tổng `Customers` trong `rfm` | 93.358 |
| Tổng `total_orders` trong `cancel_rate` | 99.441 |
| Tổng `canceled_orders` / `unavailable_orders` | 625 / 609 |
| Tổng `Revenue` các segment RFM | khoảng 15,42 triệu (khớp `Revenue`) |

## 6. Hoàn thiện

- Lưu file tại `powerbi/Olist_Dashboard.pbix`.
- Chụp mỗi trang vào `assets/dashboard/` với tên `overview.png`, `retention.png`, `rfm.png`, `revenue_optimization.png`.
- Bỏ comment dòng ảnh trong [README.md](../README.md) ở mục "Power BI Dashboard" để HR xem được.
