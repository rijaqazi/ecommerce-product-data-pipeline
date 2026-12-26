"""Format a filterable catalogue and three supporting worksheets."""

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.table import Table, TableStyleInfo

from .validator import RULES

NAVY = "17365D"
TEAL = "008C95"
GREY = "F2F4F7"
GBP = '"£"#,##0.00'


def fill(color):
    return PatternFill("solid", fgColor=color)


def band(ws, row, start, end, label, color=NAVY, size=11):
    ws.merge_cells(start_row=row, end_row=row, start_column=start, end_column=end)
    cell = ws.cell(row, start, label)
    cell.fill = fill(color)
    cell.font = Font(name="Calibri", size=size, bold=True, color="FFFFFF")
    cell.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[row].height = size + 14
    return cell


def workbook(path, rows: list, stats: dict) -> None:
    wb = Workbook()
    dash = wb.active
    dash.title = "Executive Summary"
    cat, qa, dic = [
        wb.create_sheet(n)
        for n in ("Product Catalogue", "Data Quality", "Data Dictionary")
    ]
    for ws, widths in zip(
        wb,
        [
            [16] * 10,
            [22, 56, 27, 14, 13, 19, 18, 12, 34, 35, 30],
            [27, 19, 18, 22],
            [22, 29, 18, 46, 15, 32],
        ],
    ):
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 80
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0 if ws == cat else 1
        ws.sheet_properties.tabColor = TEAL if ws in (cat, dic) else NAVY
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[col(i)].width = w
    cat.append(list(RULES))
    for i, row in enumerate(rows, 2):
        cat.append([row[k] for k in RULES])
        for cell in cat[i]:
            if cell.data_type == "f":
                cell.data_type = "s"
        cat.cell(i, 4).number_format = GBP
        for j in (9, 10):
            cell = cat.cell(i, j)
            if cell.value:
                cell.hyperlink = cell.value
                cell.value = "View product" if j == 9 else "View cover"
                cell.style = "Hyperlink"
        if len(row["product_name"]) > 48:
            cat.cell(i, 2).alignment = Alignment(wrap_text=True)
            cat.row_dimensions[i].height = 16 * (len(row["product_name"]) // 45 + 1)
    cat.freeze_panes = "C2"
    cat.print_title_rows = "1:1"
    table = Table(displayName="Books", ref=cat.dimensions)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    cat.add_table(table)
    for status, color in [("In Stock", "DDF4E5"), ("Out of Stock", "FCD9D9")]:
        cat.conditional_formatting.add(
            "F2:F" + str(len(rows) + 1),
            CellIsRule(
                operator="equal", formula=['"' + status + '"'], fill=fill(color)
            ),
        )
    band(qa, 1, 1, 4, "03   /   Validation results", size=17)
    qa.append(["Rows received", "Accepted", "Rejected", "Duplicate rows"])
    qa.append([stats[k] for k in ("extracted", "valid", "rejected", "duplicates")])
    qa.append(["Completeness", "Pass rate", "Pages", "Failed requests"])
    qa.append(
        [stats[k] for k in ("completeness", "pass_rate", "pages", "failed_requests")]
    )
    qa["A5"].number_format = qa["B5"].number_format = "0.00%"
    qa.append(["Field", "Missing", "Invalid", "Result"])
    band(dic, 1, 1, 6, "04   /   Field guide", size=17)
    dic.append(["Column", "Meaning", "Type", "Example", "Required", "Rule"])
    for k, (kind, desc, rule, _) in RULES.items():
        a, b = stats["missing"][k], stats["invalid"][k]
        qa.append([k, a, b, "Review" if a + b else "Pass"])
        dic.append(
            [k, desc, kind, rows[0][k], "No" if k == "image_url" else "Yes", rule]
        )
        dic.cell(dic.max_row, 4).alignment = Alignment(
            wrap_text=True, vertical="center"
        )
        dic.row_dimensions[dic.max_row].height = 52 if "url" in k else 30
    dic.freeze_panes = "B3"
    for ws, headers in [(qa, [2, 4, 6]), (dic, [2])]:
        for line in list(ws.rows)[1:]:
            i = line[0].row
            if ws == qa:
                ws.row_dimensions[i].height = 23
            for cell in line:
                head = i in headers
                cell.fill = fill(TEAL if head else GREY if i % 2 else "FFFFFF")
                cell.font = Font(color="FFFFFF" if head else NAVY, bold=head)
                if cell.value in ("Pass", "Review"):
                    cell.fill = fill("DDF4E5" if cell.value == "Pass" else "FCD9D9")
                if cell.data_type == "f":
                    cell.data_type = "s"
    band(
        dash,
        1,
        1,
        10,
        "01   /   Book catalogue                                      Catalogue review   •   Demo data",
        size=18,
    )
    band(
        dash,
        2,
        1,
        10,
        "Books to Scrape    /    "
        + stats["scope"]
        + "    /    Collected through "
        + stats["end"]
        + "    /    Randomly assigned prices and ratings",
        TEAL,
    )
    cards = [
        ("Products", "=COUNTA(Books[product_id])"),
        ("Categories", len(set(r["category"] for r in rows))),
        ("Mean price", "=AVERAGE(Books[price])"),
        ("Lowest price", "=MIN(Books[price])"),
        ("Highest price", "=MAX(Books[price])"),
        ("Mean rating", "=AVERAGE(Books[rating])"),
        ("In stock", '=COUNTIF(Books[availability],"In Stock")'),
        ("Out of stock", '=COUNTIF(Books[availability],"Out of Stock")'),
        ("Validation pass rate", "='Data Quality'!B5"),
        ("Last capture • UTC", stats["end"][:10]),
    ]
    for i, (label, v) in enumerate(cards):
        j = 1 + i % 5 * 2
        y = 4 + i // 5 * 3
        band(dash, y, j, j + 1, label, TEAL)
        cell = band(dash, y + 1, j, j + 1, v, NAVY, 16)
        cell.number_format = (
            GBP
            if i in (2, 3, 4)
            else "0.00"
            if i == 5
            else "0.0%"
            if i == 8
            else "#,##0"
        )
    from collections import Counter

    top = sorted(
        Counter(r["category"] for r in rows).items(), key=lambda p: (-p[1], p[0])
    )[:10]
    band(
        dash,
        41,
        1,
        10,
        "Chart data    /    Largest categories by product count at capture",
        size=12,
    )
    for j, label in [
        (1, "Category"),
        (3, "Products"),
        (4, "Mean GBP"),
        (6, "Stars"),
        (7, "Books"),
    ]:
        dash.cell(42, j, label).font = Font(bold=True, color=TEAL)
    for i, (name, _) in enumerate(top, 43):
        dash.merge_cells(f"A{i}:B{i}")
        dash.cell(i, 1, name)
        dash.cell(i, 3, f"=COUNTIF(Books[category],A{i})")
        dash.cell(
            i, 4, f"=AVERAGEIF(Books[category],A{i},Books[price])"
        ).number_format = GBP
    for i in range(43, 48):
        dash.cell(i, 6, i - 42)
        dash.cell(i, 7, f"=COUNTIF(Books[rating],F{i})")
    for j, x, n, title, anchor in [
        (3, 1, len(top), "Books by category", "A10"),
        (4, 1, len(top), "Mean price by category (GBP)", "F10"),
        (7, 6, 5, "Books by star rating", "A26"),
    ]:
        chart = BarChart()
        chart.type = "col" if j == 7 else "bar"
        chart.title = title
        chart.title.overlay = False
        chart.x_axis.delete = False
        chart.y_axis.delete = False
        chart.x_axis.tickLblPos = "low"
        chart.y_axis.tickLblPos = "low"
        chart.y_axis.majorGridlines = None
        chart.x_axis.axPos = "b" if j == 7 else "l"
        chart.y_axis.axPos = "l" if j == 7 else "b"
        chart.y_axis.numFmt = "0"
        chart.x_axis.tickLblSkip = 1
        chart.gapWidth = 55
        chart.legend = None
        chart.width = 31 if j == 7 else 15.5
        chart.height = 7.5
        chart.add_data(Reference(dash, min_col=j, min_row=43, max_row=42 + n))
        chart.set_categories(Reference(dash, min_col=x, min_row=43, max_row=42 + n))
        chart.series[0].graphicalProperties.solidFill = TEAL if j != 4 else NAVY
        chart.y_axis.scaling.min = 0
        dash.add_chart(chart, anchor)
    dash.print_area = "A1:J40"
    wb.save(path)
