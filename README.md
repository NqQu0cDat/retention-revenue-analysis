# Olist E-Commerce: Customer Retention & Revenue Optimization

Dự án Data Analyst End-to-End phân tích hành vi giữ chân khách hàng và tối ưu doanh thu trên bộ dữ liệu thương mại điện tử Olist (Brazil, ~100k đơn hàng).

## Dashboard (Power BI và Excel)
> 🚧 Đang cập nhật. Ảnh dashboard sẽ được đặt trong `assets/dashboard/` và nhúng tại đây.

<!-- ![Power BI - Overview](assets/dashboard/overview.png) -->
<!-- ![Excel - Overview](assets/dashboard/excel_overview.png) -->

Dashboard được dựng bằng cả hai công cụ, cùng nguồn dữ liệu và cùng định nghĩa chỉ số:
- **Power BI**: mô hình dữ liệu, measure DAX và bố cục trang tại [powerbi/README.md](powerbi/README.md).
- **Excel** (Power Query, Power Pivot, PivotChart): [excel/README.md](excel/README.md).

## Key Insights
Phạm vi: ~99 nghìn đơn, ~96 nghìn khách hàng duy nhất, doanh thu thực nhận R$ 15,4 triệu (chỉ tính đơn `delivered`).

**1. Giữ chân khách hàng là vấn đề lớn nhất**
- Chỉ **2,1%** khách quay lại mua sau ít nhất 1 ngày (3,0% nếu tính cả đơn đặt lần hai trong cùng ngày, vốn là đơn tách khi thanh toán). Quay lại sau từ 30 ngày chỉ còn 1,5%.
- Khách đã quay lại thường mua lần hai sau khoảng **76 ngày** (trung vị), nên cửa sổ can thiệp hợp lý là 30-90 ngày sau đơn đầu.
- Khách mua đầu tiên ở nhóm thời trang/nhà cửa quay lại nhiều hơn hẳn (`fashion_bags_accessories` 5,7%, `furniture_decor` 4,5%) so với đồ điện tử (1,6%).

**2. Doanh thu phụ thuộc vào khách mua một lần**
- Nhóm *New Customers* và *At Risk (High Value)* mang lại **66%** doanh thu; nhóm trung thành (*Loyal* + *Champions*) chỉ chiếm 5,6%.
- *At Risk (High Value)*: 13.781 khách, chi trung bình R$ 308 nhưng chưa quay lại sau khoảng 394 ngày. Đây là tệp ưu tiên cho chiến dịch win-back.

**3. Tăng trưởng đến từ số đơn, AOV đứng yên**
- 8 tháng đầu 2018 so với cùng kỳ 2017: doanh thu **+143%**, số đơn +140%, nhưng giá trị đơn trung bình chỉ +1,4% (R$ 158 lên R$ 160).
- 17/73 category tạo ra 80% doanh thu. Một số category (`cool_stuff`, `toys`, `perfumery`) tăng thấp hơn nhiều so với thị trường chung.

**4. Giao hàng và phí ship ảnh hưởng trải nghiệm**
- Đơn giao trễ (6,8%) có điểm đánh giá trung bình **2,27** so với **4,29** của đơn đúng hạn.
- Vùng Đông Bắc (CE, BA, PE) giao mất 18-21 ngày (SP: 8 ngày) và phí ship chiếm 20-23% giá hàng (SP: 14%). RJ, bang lớn thứ hai, có tới 13,5% đơn giao trễ.

**5. Đơn hủy**
- Đơn `canceled` và `unavailable` làm mất khoảng **1,75%** giá trị đơn delivered (ước tính), và mỗi đơn hủy có giá trị cao hơn đơn trung bình.

**Đề xuất hành động:** (1) chiến dịch kéo khách mua lần hai trong 30-90 ngày, ưu tiên nhóm *At Risk*; (2) tăng AOV bằng combo và ngưỡng miễn phí ship; (3) cải thiện vận chuyển ở Đông Bắc và RJ; (4) rà soát seller hay để đơn `unavailable`.

Chi tiết và biểu đồ: [01_eda](notebooks/01_eda.ipynb), [02_retention_rfm](notebooks/02_retention_rfm.ipynb), [03_revenue_optimization](notebooks/03_revenue_optimization.ipynb).

## Câu hỏi nghiệp vụ
Xem [docs/business_questions.md](docs/business_questions.md).

## Quy trình End-to-End
`data/raw` (Olist CSV) → Python (`src/`: làm sạch, Data Quality Check, Retention, RFM, Revenue) → `data/processed` → Power BI → báo cáo.

## Tech Stack
Python (pandas, scikit-learn, matplotlib/seaborn/plotly), SQL, Power BI.

## Cấu trúc repo
```
src/        mã nguồn xử lý và phân tích
notebooks/  EDA và phân tích khám phá
sql/        truy vấn SQL
data/       raw (không commit) / interim / processed
powerbi/    file .pbix, dữ liệu xuất, tài liệu
excel/      file .xlsx và tài liệu dashboard Excel
assets/     ảnh dashboard cho README
docs/       data dictionary, câu hỏi nghiệp vụ
tests/      kiểm thử
```

## Dữ liệu
Tải [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) từ Kaggle và giải nén 9 file CSV vào `data/raw/`.

## Cách chạy
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.clean_data && python -m src.retention && python -m src.rfm && python -m src.revenue
python -m src.export_for_powerbi
```

## Liên hệ
<!-- Thêm LinkedIn / email -->
