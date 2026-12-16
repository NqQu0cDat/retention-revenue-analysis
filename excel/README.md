# Excel Dashboard

File dashboard: [Retention_RFM_Dashboard.xlsx](Retention_RFM_Dashboard.xlsx), sinh tự động bằng Python (openpyxl), dùng **cùng nguồn dữ liệu** (`data/processed`) và **cùng định nghĩa chỉ số** với bản Power BI. Xem đặc tả mô hình dữ liệu và measure tại [powerbi/README.md](../powerbi/README.md).

## 0. Bản dashboard dựng bằng Python (có sẵn)

Tạo lại file bằng:
```bash
python -m src.export_excel
```
Chạy được trên Windows, Mac và Linux, không cần Power Pivot hay Excel desktop. Script có bước kiểm tra chất lượng dữ liệu (`src/data_quality.py`) trước khi xuất.

| Sheet | Nội dung |
|---|---|
| **Retention** | 4 thẻ KPI (khách trong cohort, retention tháng 1, 6, 12), đường retention trung bình, nhận định tự cập nhật, heatmap cohort 2017-01 đến 2018-05 (M1 đến M12) |
| **RFM** | 4 thẻ KPI, biểu đồ số khách và tỷ trọng doanh thu theo segment, bảng chi tiết 6 segment |
| **Revenue Optimization** | 4 thẻ KPI, Pareto top 15 category, Freight % of Price theo bang, tỷ lệ `canceled` và `unavailable` theo tháng (tách riêng) |

Lưu ý khi đọc số:
- Các tỷ lệ, tổng, tỷ trọng, KPI và dòng trung bình có trọng số là **công thức Excel**, tham chiếu các bảng trong sheet.
- Doanh thu chỉ tính đơn `delivered`, trong khoảng 2017-01 đến 2018-08 (tổng 15.175.520,24 BRL). Khác với tổng 15.419.773,75 ở mục 6 vì mục 6 chưa lọc thời gian.
- Retention: ô trống = chưa tới kỳ quan sát; ô 0.0% = đã quan sát nhưng không có khách quay lại.
- Dòng category không có tên được gộp vào `(unknown)`.
- Biểu đồ của file này là biểu đồ Excel thường, không phải PivotChart, nên không có Slicer.

---

## Phụ lục: cách dựng bằng Power Query và Power Pivot (Windows)
Các mục dưới đây mô tả cách dựng phiên bản có Slicer và Data Model, chưa được thực hiện.

## 1. Yêu cầu
- Excel bản Windows (Microsoft 365 hoặc Pro Plus) có **Power Pivot**. Excel trên Mac không có Power Pivot.
- **Power View đã bị Microsoft gỡ bỏ**, không dùng. Thay bằng PivotChart, Slicer và Timeline.
- Nguồn dữ liệu: 4 CSV trong [../powerbi/data_export/](../powerbi/data_export/) (`revenue`, `cohort_retention`, `rfm`, `cancel_rate`).

## 2. Nạp dữ liệu bằng Power Query
Data > Get Data > From File > From Text/CSV, chọn từng file rồi **Transform Data**. Khi tải về chọn **Only Create Connection** và **Add this data to the Data Model** để tránh làm phình sheet.

**Lưu ý quan trọng về locale:** CSV dùng dấu chấm làm dấu thập phân. Nếu Excel đang ở locale Việt/Châu Âu, đặt kiểu cột số bằng *Using Locale... > English (United States)*, nếu không `1234.56` có thể bị đọc sai thành ngày hoặc text.

**Cột `MonthStart`** (thêm trong Power Query cho `revenue`, `cancel_rate`, `cohort_retention`):
```m
= Table.AddColumn(Source, "MonthStart", each Date.FromText([order_month] & "-01"), type date)
```
(với `cohort_retention` thay `order_month` bằng `cohort_month`)

**Bảng `Dim_Date`** (Blank Query > Advanced Editor), 20 tháng từ 2017-01 đến 2018-08:
```m
let
    Months = List.Transform({0..19}, each Date.AddMonths(#date(2017, 1, 1), _)),
    T = Table.FromList(Months, Splitter.SplitByNothing(), {"MonthStart"}, null, ExtraValues.Error),
    Typed = Table.TransformColumnTypes(T, {{"MonthStart", type date}}),
    WithYear = Table.AddColumn(Typed, "Year", each Date.Year([MonthStart]), Int64.Type),
    WithName = Table.AddColumn(WithYear, "MonthName", each Date.ToText([MonthStart], "yyyy-MM"), type text)
in
    WithName
```

**Lọc phạm vi thời gian** ngay trong Power Query (`Table.SelectRows`) để tránh các tháng nhiễu:
- `revenue`, `cancel_rate`: giữ `order_month` từ `2017-01` đến `2018-08`.
- `cohort_retention`: giữ `cohort_month` từ `2017-01` đến `2018-05`, và `period` từ 0 đến 12.

**Thứ tự segment cho `rfm`:** thêm cột `SegmentOrder` rồi trong Power Pivot đặt *Sort by Column* cho `segment`:
```m
= Table.AddColumn(Source, "SegmentOrder", each
    if [segment] = "Champions" then 1
    else if [segment] = "Loyal" then 2
    else if [segment] = "New Customers" then 3
    else if [segment] = "Need Attention" then 4
    else if [segment] = "At Risk (High Value)" then 5
    else 6, Int64.Type)
```

## 3. Mô hình dữ liệu (Power Pivot)
Power Pivot > Manage > Diagram View, tạo quan hệ một-nhiều từ `Dim_Date[MonthStart]` tới `revenue[MonthStart]` và `cancel_rate[MonthStart]`. Đặt `Dim_Date` làm **Date Table** (Design > Mark as Date Table). `cohort_retention` nối qua `MonthStart` của cohort (hoặc để độc lập), `rfm` đứng riêng.

## 4. Measure DAX
Tạo trong **Power Pivot > Calculation Area** hoặc Excel **Power Pivot > Measures > New Measure**. Dùng nguyên các measure ở mục 3 của [powerbi/README.md](../powerbi/README.md) (`Revenue`, `Freight % of Price`, `Cohort Size`, `Retention Rate`, `Customers`, `Revenue Share % (RFM)`, `Canceled Rate`, `Unavailable Rate`...). Cùng các lưu ý: không `SUM` cột `cohort_size` và `customers`, `Orders`/`AOV` chỉ là xấp xỉ.

**Measure bổ sung cho Pareto** (PivotChart không có sẵn biểu đồ Pareto từ PivotTable):
```dax
Cumulative Revenue % =
VAR cur = [Revenue]
VAR tbl = ADDCOLUMNS ( ALL ( revenue[product_category_name_english] ), "@rev", [Revenue] )
RETURN DIVIDE ( SUMX ( FILTER ( tbl, [@rev] >= cur ), [@rev] ), SUMX ( tbl, [@rev] ) )
```
Dùng PivotChart kết hợp: cột là `Revenue`, đường trên trục phụ là `Cumulative Revenue %`, sắp xếp category theo `Revenue` giảm dần.

## 5. Bố cục các sheet

| Sheet | Nội dung | Công cụ |
|---|---|---|
| **Overview** | Thẻ KPI (ô liên kết `CUBEVALUE` hoặc PivotTable), doanh thu theo tháng, top 10 category, doanh thu theo bang | PivotChart, Slicer `Year` và `customer_state`, Timeline |
| **Retention** | Heatmap cohort: hàng `cohort_month`, cột `period` (1 đến 12), giá trị `Retention Rate` | PivotTable + Conditional Formatting > Color Scale (chọn *All cells showing values*) |
| **RFM** | Số khách và tỷ trọng doanh thu theo `segment`, bảng tóm tắt segment | PivotChart cột ghép, PivotTable, Slicer `segment` |
| **Revenue Optimization** | Pareto category, `Freight % of Price` theo bang, tỷ lệ hủy theo tháng (tách `canceled` và `unavailable`) | PivotChart kết hợp (cột + đường), Slicer |

Mẹo trình bày: ẩn gridlines và ô PivotTable gốc phía sau chart, dùng bảng màu nhất quán (mỗi segment một màu cố định), tiêu đề sheet nêu kết luận (ví dụ "66% doanh thu đến từ khách mua một lần"), ghi chú định nghĩa doanh thu ở chân sheet.

## 6. Kiểm tra đối chiếu
Giống [mục 5 của powerbi/README.md](../powerbi/README.md): tổng `Revenue` 15.419.773,75 (khi chưa lọc thời gian), 93.358 khách trong `rfm`, 99.441 đơn, 625 `canceled` và 609 `unavailable` trong `cancel_rate`. Lưu ý các số này chỉ khớp khi **chưa** áp bộ lọc thời gian ở mục 2; sau khi lọc 2017-01 đến 2018-08, tổng sẽ nhỏ hơn một chút.

## 7. Hoàn thiện
- Lưu file tại `excel/Olist_Dashboard.xlsx`.
- Chụp mỗi sheet vào `assets/dashboard/` với tên `excel_overview.png`, `excel_retention.png`, `excel_rfm.png`, `excel_revenue_optimization.png`.
- Cập nhật mục Dashboard trong [README.md](../README.md) để nhúng ảnh.
