# Olist E-Commerce: Customer Retention & Revenue Optimization

Dự án Data Analyst End-to-End phân tích hành vi giữ chân khách hàng và tối ưu doanh thu trên bộ dữ liệu thương mại điện tử Olist (Brazil, ~100k đơn hàng).

## Power BI Dashboard
> 🚧 Đang cập nhật. Ảnh dashboard sẽ được đặt trong `assets/dashboard/` và nhúng tại đây.

<!-- ![Overview](assets/dashboard/overview.png) -->

Chi tiết mô hình dữ liệu và measure DAX: [powerbi/README.md](powerbi/README.md)

## Key Insights
> 🚧 Sẽ cập nhật sau khi hoàn thành phân tích.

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
