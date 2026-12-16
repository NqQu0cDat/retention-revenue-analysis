"""Tạo dashboard Excel (Retention + RFM + Revenue Optimization) bằng openpyxl.

Bố cục chung cho mọi sheet (lưới đối xứng, nội dung nằm giữa):
    cột A và R = lề; cột B..Q = 16 cột nội dung (rộng bằng nhau)
    hàng 1-3 = banner, hàng 5-8 = 4 thẻ KPI, từ hàng 10 = biểu đồ, rồi bảng chi tiết.
"""
import logging

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties

from src.config import PROCESSED_DIR, ROOT_DIR
from src.data_quality import run_quality_checks

logger = logging.getLogger(__name__)

OUTPUT_PATH = ROOT_DIR / "excel" / "Retention_RFM_Dashboard.xlsx"

# Phạm vi lọc giống đặc tả trong excel/README.md (bỏ các tháng nhiễu)
COHORT_FROM, COHORT_TO, MAX_PERIOD = "2017-01", "2018-05", 12
REVENUE_FROM, REVENUE_TO, TOP_N_CATEGORIES = "2017-01", "2018-08", 15
DATA_END = "2018-08"  # tháng cuối có dữ liệu đáng tin cậy

# Thứ tự và màu cố định cho từng segment
SEGMENT_ORDER = ["Champions", "Loyal", "New Customers", "Need Attention", "At Risk (High Value)", "Lost"]
SEGMENT_COLORS = {
    "Champions": "1F4E79", "Loyal": "2E75B6", "New Customers": "70AD47",
    "Need Attention": "FFC000", "At Risk (High Value)": "ED7D31", "Lost": "A5A5A5",
}

# Bảng màu dashboard
NAVY, BLUE, ORANGE, GREEN = "1F3A5F", "2E75B6", "ED7D31", "70AD47"
BG, WHITE, GRAY_TXT, GRID = "EEF2F7", "FFFFFF", "6B7280", "D9DEE5"

FIRST_COL, LAST_COL = 2, 17          # B..Q
LEFT_HALF = (2, 9)                   # B..I
RIGHT_HALF = (10, 17)                # J..Q
CHART_W = 17.0                       # cm, vừa 8 cột
SIDE = Side(style="thin", color=GRID)
BOX = Border(left=SIDE, right=SIDE, top=SIDE, bottom=SIDE)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def _new_sheet(wb: Workbook, title: str, tab_color: str, max_row: int, heading: str, sub: str,
               first: bool = False) -> "Worksheet":
    """Tạo sheet với nền xám, lề hai bên, banner tiêu đề và cấu hình in."""
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.sheet_properties.tabColor = tab_color
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    for r in range(1, max_row + 1):
        for c in range(1, LAST_COL + 2):
            ws.cell(row=r, column=c).fill = _fill(BG)
    ws.column_dimensions["A"].width = ws.column_dimensions[L(LAST_COL + 1)].width = 4
    for c in range(FIRST_COL, LAST_COL + 1):
        ws.column_dimensions[L(c)].width = 11

    ws.merge_cells(start_row=1, start_column=FIRST_COL, end_row=2, end_column=LAST_COL)
    t = ws.cell(row=1, column=FIRST_COL, value=heading)
    t.font, t.alignment = Font(bold=True, size=22, color=WHITE), CENTER
    ws.merge_cells(start_row=3, start_column=FIRST_COL, end_row=3, end_column=LAST_COL)
    s = ws.cell(row=3, column=FIRST_COL, value=sub)
    s.font, s.alignment = Font(italic=True, size=10, color=WHITE), CENTER
    for c in range(FIRST_COL, LAST_COL + 1):
        for r in (1, 2):
            ws.cell(row=r, column=c).fill = _fill(NAVY)
        ws.cell(row=3, column=c).fill = _fill(BLUE)
    ws.row_dimensions[1].height = ws.row_dimensions[2].height = 20
    ws.row_dimensions[4].height = 8
    ws.row_dimensions[9].height = 8

    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.print_options.horizontalCentered = True
    return ws


def _merge(ws, row: int, c1: int, c2: int, value=None, r2: int | None = None) -> "Cell":
    ws.merge_cells(start_row=row, start_column=c1, end_row=r2 or row, end_column=c2)
    cell = ws.cell(row=row, column=c1, value=value)
    cell.alignment = CENTER
    return cell


def _kpi_cards(ws, cards: list[dict]) -> None:
    """4 thẻ KPI (mỗi thẻ rộng 4 cột) ở hàng 5-8. Khe giữa các thẻ = viền cùng màu nền."""
    gap = Side(style="thick", color=BG)
    for i, card in enumerate(cards):
        c1, c2 = FIRST_COL + 4 * i, FIRST_COL + 4 * i + 3
        for r in range(5, 9):
            for c in range(c1, c2 + 1):
                cell = ws.cell(row=r, column=c)
                cell.fill = _fill(WHITE)
                cell.border = Border(left=gap if c == c1 else None, right=gap if c == c2 else None,
                                     top=Side(style="thick", color=card["color"]) if r == 5 else None)
        lab = _merge(ws, 5, c1, c2, card["label"])
        lab.font = Font(bold=True, size=10, color=GRAY_TXT)
        val = _merge(ws, 6, c1, c2, card["value"], r2=7)
        val.font, val.number_format = Font(bold=True, size=24, color=card["color"]), card["fmt"]
        note = _merge(ws, 8, c1, c2, card["note"])
        note.font = Font(size=9, color=GRAY_TXT)
    ws.row_dimensions[5].height = 22
    ws.row_dimensions[6].height = ws.row_dimensions[7].height = 22
    ws.row_dimensions[8].height = 18


def _section(ws, row: int, c1: int, c2: int, text: str) -> None:
    cell = _merge(ws, row, c1, c2, text)
    cell.font = Font(bold=True, size=12, color=NAVY)
    for c in range(c1, c2 + 1):
        ws.cell(row=row, column=c).border = Border(bottom=Side(style="medium", color=BLUE))
    ws.row_dimensions[row].height = 22


def _table(ws, top: int, left: int, headers: list[str], spans: list[int], rows: list[list],
           fmts: list[str | None]) -> int:
    """Bảng căn giữa; mỗi cột có thể gộp nhiều ô (spans). Trả về hàng cuối."""
    def write(r: int, values: list, header: bool = False) -> None:
        c = left
        for i, v in enumerate(values):
            end = c + spans[i] - 1
            if spans[i] > 1:
                ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=end)
            cell = ws.cell(row=r, column=c, value=v)
            for cc in range(c, end + 1):
                ws.cell(row=r, column=cc).border = BOX
                ws.cell(row=r, column=cc).fill = _fill(NAVY if header else WHITE)
            cell.alignment = CENTER
            if header:
                cell.font = Font(bold=True, color=WHITE)
            elif fmts[i]:
                cell.number_format = fmts[i]
            c = end + 1

    write(top, headers, header=True)
    ws.row_dimensions[top].height = 30
    for k, row in enumerate(rows, start=1):
        write(top + k, row)
    return top + len(rows)


def _style_axes(chart) -> None:
    chart.x_axis.delete = chart.y_axis.delete = False
    try:
        chart.roundedCorners = False
    except AttributeError:
        pass


# ---------------------------------------------------------------- Retention
def build_retention_sheet(wb: Workbook, cohort: pd.DataFrame) -> None:
    df = cohort[cohort["cohort_month"].between(COHORT_FROM, COHORT_TO) & cohort["period"].between(1, MAX_PERIOD)]
    sizes = (cohort[cohort["cohort_month"].between(COHORT_FROM, COHORT_TO)]
             .drop_duplicates("cohort_month").set_index("cohort_month")["cohort_size"])
    periods = list(range(1, MAX_PERIOD + 1))
    heat = df.pivot(index="cohort_month", columns="period", values="retention_rate").reindex(
        index=sizes.index, columns=periods)
    # CSV chỉ lưu kỳ có khách quay lại: kỳ đã quan sát mà vắng mặt = 0%,
    # kỳ chưa tới (cohort_month + period > DATA_END) để trống
    for cm in heat.index:
        for p in periods:
            observed = (pd.Period(cm) + p) <= pd.Period(DATA_END)
            heat.at[cm, p] = 0.0 if (observed and pd.isna(heat.at[cm, p])) else (
                heat.at[cm, p] if observed else float("nan"))

    n = len(heat)
    top_chart, heat_title = 11, 11 + 18 + 1          # biểu đồ hàng 11-28, tiêu đề heatmap hàng 30
    t_top = heat_title + 1                           # hàng header bảng
    t_first, t_last = t_top + 1, t_top + n
    avg_row = t_last + 1
    ws = _new_sheet(wb, "Retention", BLUE, avg_row + 4, "COHORT RETENTION",
                    "Tỷ lệ khách quay lại mua theo tháng kể từ lần mua đầu  |  chỉ đơn delivered  |  "
                    f"cohort {COHORT_FROM} đến {COHORT_TO}", first=True)

    # --- Bảng heatmap (cột C..P: Cohort, Size, M1..M12), căn giữa ---
    rows = [[cm, int(sizes[cm])] + [None if pd.isna(heat.at[cm, p]) else float(heat.at[cm, p]) for p in periods]
            for cm in heat.index]
    rows.append(["Weighted avg", None] + [None] * len(periods))
    _section(ws, heat_title, 3, 16, "Heatmap cohort: dòng = tháng mua đầu, cột = số tháng sau đó")
    _table(ws, t_top, 3, ["Cohort", "Cohort size"] + [f"M{p}" for p in periods], [1] * (2 + len(periods)),
           rows, [None, "#,##0"] + ["0.0%"] * len(periods))
    c_m1, c_m12 = 5, 5 + len(periods) - 1           # cột E..P
    for j in range(len(periods)):
        col = L(c_m1 + j)
        # Trung bình có trọng số theo cohort size, chỉ tính cohort đã quan sát được kỳ đó
        f = (f"=IFERROR(SUMPRODUCT($D${t_first}:$D${t_last},{col}{t_first}:{col}{t_last})"
             f"/SUMIF({col}{t_first}:{col}{t_last},\"<>\",$D${t_first}:$D${t_last}),\"\")")
        c = ws.cell(row=avg_row, column=c_m1 + j, value=f)
        c.number_format, c.font = "0.0%", Font(bold=True, color=NAVY)
    ws.cell(row=avg_row, column=3).font = Font(bold=True, color=NAVY)
    ws.conditional_formatting.add(
        f"{L(c_m1)}{t_first}:{L(c_m12)}{t_last}",
        ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color=BLUE))
    note = _merge(ws, avg_row + 2, 3, 16,
                  "Ô trống = chưa tới kỳ quan sát. Ô 0.0% = đã quan sát nhưng không có khách quay lại. "
                  "Tháng 0 (100%) được ẩn.")
    note.font = Font(italic=True, size=9, color=GRAY_TXT)

    # --- Thẻ KPI (công thức tham chiếu bảng) ---
    avg = lambda p: f"={L(c_m1 + p - 1)}{avg_row}"
    _kpi_cards(ws, [
        dict(label="KHÁCH TRONG CÁC COHORT", value=f"=SUM(D{t_first}:D{t_last})", fmt="#,##0",
             note="khách mua lần đầu (customer_unique_id)", color=NAVY),
        dict(label="RETENTION THÁNG 1", value=avg(1), fmt="0.0%", note="trung bình có trọng số", color=ORANGE),
        dict(label="RETENTION THÁNG 6", value=avg(6), fmt="0.0%", note="trung bình có trọng số", color=BLUE),
        dict(label="RETENTION THÁNG 12", value=avg(12), fmt="0.0%", note="trung bình có trọng số", color=GREEN),
    ])

    # --- Biểu đồ đường + nhận định ---
    _section(ws, top_chart - 1, *LEFT_HALF, "Retention trung bình theo tháng")
    _section(ws, top_chart - 1, *RIGHT_HALF, "Nhận định")
    ch = LineChart()
    ch.add_data(Reference(ws, min_col=c_m1, max_col=c_m12, min_row=avg_row), from_rows=True)
    ch.set_categories(Reference(ws, min_col=c_m1, max_col=c_m12, min_row=t_top))
    ch.series[0].graphicalProperties.line.solidFill = BLUE
    ch.series[0].graphicalProperties.line.width = 28000
    ch.series[0].marker.symbol = "circle"
    ch.series[0].marker.size = 7
    ch.series[0].marker.graphicalProperties.solidFill = BLUE
    ch.y_axis.number_format, ch.legend = "0.0%", None
    ch.height, ch.width = 9.2, CHART_W
    _style_axes(ch)
    ws.add_chart(ch, f"B{top_chart}")

    ins = _merge(ws, top_chart, RIGHT_HALF[0], RIGHT_HALF[1],
                 ('="Chỉ "&ROUND(' + avg(1)[1:] + '*100,1)&"% khách quay lại mua trong tháng đầu tiên."'
                  '&CHAR(10)&CHAR(10)&"Sau 6 tháng: "&ROUND(' + avg(6)[1:] + '*100,1)&"%, sau 12 tháng: "&ROUND('
                  + avg(12)[1:] + '*100,1)&"%."&CHAR(10)&CHAR(10)&"Khách mới gần như không quay lại, '
                  'nên tăng trưởng phụ thuộc vào việc thu hút khách mới. Cần chương trình giữ chân '
                  'ngay sau đơn đầu tiên."'),
                 r2=top_chart + 17)
    ins.font = Font(size=12, color=NAVY)
    ins.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r in range(top_chart, top_chart + 18):
        for c in range(RIGHT_HALF[0], RIGHT_HALF[1] + 1):
            ws.cell(row=r, column=c).fill = _fill(WHITE)
            ws.cell(row=r, column=c).border = BOX


# ---------------------------------------------------------------- RFM
def build_rfm_sheet(wb: Workbook, rfm: pd.DataFrame) -> None:
    summary = (
        rfm.groupby("segment")
        .agg(customers=("customer_unique_id", "nunique"), revenue=("monetary", "sum"),
             avg_recency=("recency", "mean"), avg_frequency=("frequency", "mean"))
        .reindex(SEGMENT_ORDER)
    )
    n = len(summary)
    top_chart, t_title = 11, 30
    t_top = t_title + 1
    first, last, total = t_top + 1, t_top + n, t_top + n + 1
    ws = _new_sheet(wb, "RFM", GREEN, total + 3, "RFM SEGMENTATION",
                    "Phân khúc khách hàng theo Recency, Frequency, Monetary  |  doanh thu = đơn delivered")

    # Cột bảng: Segment(E:G) | Customers H | %Cust I | Revenue J | %Rev K | Avg rev L | Recency M | Freq N
    left = 5
    c_seg, c_cust, c_pcust, c_rev, c_prev = left, left + 3, left + 4, left + 5, left + 6
    rows = []
    for r, (seg, row) in enumerate(summary.iterrows(), start=first):
        rows.append([seg, int(row.customers), f"={L(c_cust)}{r}/{L(c_cust)}${total}",
                     round(float(row.revenue), 2), f"={L(c_rev)}{r}/{L(c_rev)}${total}",
                     f"={L(c_rev)}{r}/{L(c_cust)}{r}", round(float(row.avg_recency), 1),
                     round(float(row.avg_frequency), 2)])
    rows.append(["Total", f"=SUM({L(c_cust)}{first}:{L(c_cust)}{last})", f"=SUM({L(c_pcust)}{first}:{L(c_pcust)}{last})",
                 f"=SUM({L(c_rev)}{first}:{L(c_rev)}{last})", f"=SUM({L(c_prev)}{first}:{L(c_prev)}{last})",
                 f"={L(c_rev)}{total}/{L(c_cust)}{total}", None, None])
    _section(ws, t_title, left, left + 9, "Chi tiết từng segment")
    _table(ws, t_top, left, ["Segment", "Customers", "% Customers", "Revenue (BRL)", "% Revenue",
                             "Avg revenue / customer", "Avg recency (ngày)", "Avg frequency"],
           [3, 1, 1, 1, 1, 1, 1, 1], rows,
           [None, "#,##0", "0.0%", "#,##0", "0.0%", "#,##0.00", "0.0", "0.00"])
    for i, seg in enumerate(SEGMENT_ORDER):
        c = ws.cell(row=first + i, column=c_seg)
        for cc in range(c_seg, c_seg + 3):
            ws.cell(row=first + i, column=cc).fill = _fill(SEGMENT_COLORS[seg])
        c.font = Font(bold=True, color="000000" if seg == "Need Attention" else WHITE)
    for c in range(c_seg, left + 10):
        ws.cell(row=total, column=c).font = Font(bold=True, color=NAVY)

    seg_rng = f"{L(c_seg)}{first}:{L(c_seg)}{last}"
    _kpi_cards(ws, [
        dict(label="TỔNG KHÁCH HÀNG", value=f"={L(c_cust)}{total}", fmt="#,##0",
             note="khách duy nhất (customer_unique_id)", color=NAVY),
        dict(label="TỔNG DOANH THU (BRL)", value=f"={L(c_rev)}{total}", fmt="#,##0",
             note="đơn delivered", color=BLUE),
        dict(label="SEGMENT DOANH THU LỚN NHẤT",
             value=f"=INDEX({seg_rng},MATCH(MAX({L(c_prev)}{first}:{L(c_prev)}{last}),{L(c_prev)}{first}:{L(c_prev)}{last},0))",
             fmt="General", note="theo tỷ trọng doanh thu", color=GREEN),
        dict(label="CHAMPIONS + LOYAL: % DOANH THU",
             value=f"={L(c_prev)}{first}+{L(c_prev)}{first + 1}", fmt="0.0%",
             note="nhóm khách trung thành", color=ORANGE),
    ])
    # Giá trị thẻ 3 là chữ dài: giảm cỡ chữ cho vừa thẻ
    ws.cell(row=6, column=FIRST_COL + 8).font = Font(bold=True, size=16, color=GREEN)

    _section(ws, top_chart - 1, *LEFT_HALF, "Số khách theo segment")
    _section(ws, top_chart - 1, *RIGHT_HALF, "Tỷ trọng doanh thu theo segment")

    def bar(data_col: int, anchor: str, fmt: str) -> None:
        ch = BarChart()
        ch.type, ch.legend = "col", None
        ch.add_data(Reference(ws, min_col=data_col, min_row=first, max_row=last), titles_from_data=False)
        ch.set_categories(Reference(ws, min_col=c_seg, min_row=first, max_row=last))
        ch.y_axis.number_format = fmt
        ch.height, ch.width, ch.gapWidth = 9.2, CHART_W, 60
        for i, seg in enumerate(SEGMENT_ORDER):  # màu cố định theo segment
            pt = DataPoint(idx=i)
            pt.graphicalProperties.solidFill = SEGMENT_COLORS[seg]
            ch.series[0].dPt.append(pt)
        _style_axes(ch)
        ws.add_chart(ch, anchor)

    bar(c_cust, f"B{top_chart}", "#,##0")
    bar(c_prev, f"J{top_chart}", "0%")


# ---------------------------------------------------------------- Revenue
def build_revenue_sheet(wb: Workbook, revenue: pd.DataFrame, cancel: pd.DataFrame) -> None:
    rev = revenue[revenue["order_month"].between(REVENUE_FROM, REVENUE_TO)].copy()
    rev["product_category_name_english"] = rev["product_category_name_english"].fillna("(unknown)")
    cn = cancel[cancel["order_month"].between(REVENUE_FROM, REVENUE_TO)]

    by_cat = rev.groupby("product_category_name_english")["total_revenue"].sum().sort_values(ascending=False)
    cat_rows = list(by_cat.head(TOP_N_CATEGORIES).items()) + [("(others)", float(by_cat.iloc[TOP_N_CATEGORIES:].sum()))]
    by_state = rev.groupby("customer_state").agg(product=("product_revenue", "sum"), freight=("freight_revenue", "sum"))
    by_state["pct"] = by_state["freight"] / by_state["product"]
    by_state = by_state.sort_values("pct", ascending=False)

    # Vị trí các khối: mỗi khối = tiêu đề + [biểu đồ | bảng]
    s1 = 10
    s1_h = len(cat_rows) + 2                       # header + dòng + total
    s2 = s1 + max(s1_h, 18) + 2
    s2_h = len(by_state) + 1
    s3 = s2 + max(s2_h, 18) + 2
    s3_h = len(cn) + 1
    end = s3 + max(s3_h, 18) + 2
    ws = _new_sheet(wb, "Revenue Optimization", ORANGE, end, "REVENUE OPTIMIZATION",
                    f"Dồn doanh thu, chi phí vận chuyển, tỷ lệ hủy  |  {REVENUE_FROM} đến {REVENUE_TO}  |  "
                    "doanh thu = đơn delivered, canceled và unavailable tách riêng")

    # --- 1. Pareto ---
    p_top, p_first = s1 + 1, s1 + 2
    p_last_top = p_top + TOP_N_CATEGORIES            # hàng category thứ N
    p_last = p_top + len(cat_rows)
    p_total = p_last + 1
    rows = []
    for r, (cat, val) in enumerate(cat_rows, start=p_first):
        rows.append([cat, round(float(val), 2), f"=M{r}/M${p_total}", f"=SUM(O${p_first}:O{r})"])
    rows.append(["Total", f"=SUM(M{p_first}:M{p_last})", f"=SUM(O{p_first}:O{p_last})", None])
    _section(ws, s1, *LEFT_HALF, f"Pareto: top {TOP_N_CATEGORIES} category theo doanh thu")
    _section(ws, s1, *RIGHT_HALF, "Bảng Pareto")
    _table(ws, p_top, 10, ["Category", "Revenue (BRL)", "% Revenue", "Cumulative %"], [3, 2, 1, 2], rows,
           [None, "#,##0", "0.0%", "0.0%"])
    # Cột: J:L category | M:N revenue | O % | P:Q cumulative
    bars = BarChart()
    bars.type, bars.gapWidth = "col", 50
    bars.add_data(Reference(ws, min_col=13, min_row=p_first, max_row=p_last_top))
    bars.set_categories(Reference(ws, min_col=10, min_row=p_first, max_row=p_last_top))
    bars.series[0].graphicalProperties.solidFill = BLUE
    bars.y_axis.number_format, bars.legend = "#,##0", None
    line = LineChart()
    line.add_data(Reference(ws, min_col=16, min_row=p_first, max_row=p_last_top))
    line.series[0].graphicalProperties.line.solidFill = ORANGE
    line.series[0].graphicalProperties.line.width = 28000
    line.y_axis.axId, line.y_axis.number_format = 200, "0%"
    line.y_axis.crosses, line.y_axis.scaling.max, line.y_axis.scaling.min = "max", 1, 0
    bars += line
    bars.height, bars.width = 9.2, CHART_W
    _style_axes(bars)
    line.y_axis.delete = False
    ws.add_chart(bars, f"B{s1 + 1}")

    # --- 2. Freight % theo bang ---
    f_top, f_first = s2 + 1, s2 + 2
    f_last = f_top + len(by_state)
    rows = [[st, round(float(r_["product"]), 2), round(float(r_["freight"]), 2), f"=M{i}/K{i}"]
            for i, (st, r_) in enumerate(by_state.iterrows(), start=f_first)]
    _section(ws, s2, *LEFT_HALF, "Freight % of Price theo bang")
    _section(ws, s2, *RIGHT_HALF, "Bảng Freight")
    _table(ws, f_top, 10, ["State", "Product revenue", "Freight revenue", "Freight % of Price"], [1, 2, 2, 3], rows,
           [None, "#,##0", "#,##0", "0.0%"])
    # Cột: J state | K:L product | M:N freight | O:Q %  -> công thức dùng K (product), M (freight), cột % ở O
    for i in range(f_first, f_last + 1):
        ws.cell(row=i, column=15).value = f"=M{i}/K{i}"
    ws.conditional_formatting.add(f"O{f_first}:O{f_last}", ColorScaleRule(
        start_type="min", start_color="FFFFFF", end_type="max", end_color=ORANGE))
    fch = BarChart()
    fch.type, fch.legend, fch.gapWidth = "bar", None, 40
    fch.add_data(Reference(ws, min_col=15, min_row=f_first, max_row=f_last))
    fch.set_categories(Reference(ws, min_col=10, min_row=f_first, max_row=f_last))
    fch.series[0].graphicalProperties.solidFill = ORANGE
    fch.x_axis.scaling.orientation = "maxMin"        # bang cao nhất nằm trên cùng
    fch.y_axis.number_format = "0%"
    fch.height, fch.width = 0.53 * max(s2_h, 18), CHART_W
    _style_axes(fch)
    ws.add_chart(fch, f"B{s2 + 1}")

    # --- 3. Tỷ lệ hủy theo tháng ---
    c_top, c_first = s3 + 1, s3 + 2
    c_last = c_top + len(cn)
    rows = [[row["order_month"], int(row["total_orders"]), int(row["canceled_orders"]),
             int(row["unavailable_orders"]), f"=L{i}/K{i}", f"=M{i}/K{i}"]
            for i, (_, row) in enumerate(cn.iterrows(), start=c_first)]
    _section(ws, s3, *LEFT_HALF, "Tỷ lệ canceled và unavailable theo tháng")
    _section(ws, s3, *RIGHT_HALF, "Bảng đơn hủy")
    _table(ws, c_top, 10, ["Month", "Total orders", "Canceled", "Unavailable", "Canceled rate", "Unavailable rate"],
           [1, 1, 1, 1, 1, 1], rows, [None, "#,##0", "#,##0", "#,##0", "0.00%", "0.00%"])
    # Cột: J month | K total | L canceled | M unavailable | N canceled rate | O unavailable rate
    for i in range(c_first, c_last + 1):
        ws.cell(row=i, column=14).value = f"=L{i}/K{i}"
        ws.cell(row=i, column=15).value = f"=M{i}/K{i}"
    cch = LineChart()
    cch.add_data(Reference(ws, min_col=14, max_col=15, min_row=c_top, max_row=c_last), titles_from_data=True)
    cch.set_categories(Reference(ws, min_col=10, min_row=c_first, max_row=c_last))
    for s, color in zip(cch.series, (ORANGE, BLUE)):
        s.graphicalProperties.line.solidFill = color
        s.graphicalProperties.line.width = 28000
    cch.y_axis.number_format = "0.0%"
    cch.legend.position = "b"
    cch.height, cch.width = 9.2, CHART_W
    _style_axes(cch)
    ws.add_chart(cch, f"B{s3 + 1}")

    # --- Thẻ KPI ---
    _kpi_cards(ws, [
        dict(label="TỔNG DOANH THU (BRL)", value=f"=M{p_total}", fmt="#,##0",
             note=f"đơn delivered, {REVENUE_FROM} đến {REVENUE_TO}", color=NAVY),
        dict(label=f"TOP {TOP_N_CATEGORIES} CATEGORY", value=f"=P{p_last_top}", fmt="0.0%",
             note="chiếm bao nhiêu % doanh thu", color=BLUE),
        dict(label="FREIGHT % OF PRICE", value=f"=SUM(M{f_first}:M{f_last})/SUM(K{f_first}:K{f_last})", fmt="0.0%",
             note="phí vận chuyển / giá sản phẩm", color=ORANGE),
        dict(label="TỶ LỆ ĐƠN HỦY", value=f"=(SUM(L{c_first}:L{c_last})+SUM(M{c_first}:M{c_last}))/SUM(K{c_first}:K{c_last})",
             fmt="0.00%", note="canceled + unavailable, trên tổng đơn", color=GREEN),
    ])


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    data = {name: pd.read_csv(PROCESSED_DIR / f"{name}.csv") for name in ("cohort_retention", "rfm", "revenue", "cancel_rate")}
    for name, df in data.items():
        run_quality_checks(df, name)

    wb = Workbook()
    build_retention_sheet(wb, data["cohort_retention"])
    build_rfm_sheet(wb, data["rfm"])
    build_revenue_sheet(wb, data["revenue"], data["cancel_rate"])
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_PATH)
    logger.info("Đã tạo %s", OUTPUT_PATH)


if __name__ == "__main__":
    main()
