"""BRD 3.2 workbook: Sheet 1 lists published stories by score, Sheet 2 summarizes the period."""

from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from bc02.config import Configuration

NOTICE = "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."
STORIES_SHEET = "Danh sách tin"
SUMMARY_SHEET = "Tổng hợp kỳ"
HEADERS = [
    "Scope",
    "Tiêu đề",
    "Tóm tắt",
    "Chiều thông tin",
    "Quốc gia",
    "Ngôn ngữ gốc",
    "Link gốc",
    "Link cùng nội dung",
    "Ngày đăng",
    "Ngày thu thập",
    "Số nguồn độc lập",
    "Điểm xếp hạng",
    "Thông số sản phẩm",
    "Phản hồi nổi bật",
    "Dữ liệu mâu thuẫn",
    "Cần kiểm tra",
    "Lý do",
]
LINK_COLUMN = HEADERS.index("Link gốc") + 1


def put(sheet: Worksheet, row: int, column: int, value: Any) -> Cell:
    cell = sheet.cell(row=row, column=column, value=value)
    assert isinstance(cell, Cell)
    # Web text such as "=HYPERLINK(...)" must stay text, never become a formula.
    if isinstance(value, str):
        cell.data_type = "s"
    return cell


def story_values(row: dict[str, Any], config: Configuration) -> list[Any]:
    names = {pack.domain_id: pack.name for pack in config.domains}
    labels = config.pipeline.dimension_labels
    links = [str(url) for url in row["links"]]
    return [
        names.get(row["domain_id"], row["domain_id"]),
        row["title"],
        row["summary"],
        labels.get(row["dimension"], row["dimension"]),
        row["country"],
        row["language"],
        links[0] if links else config.pipeline.extraction["missing_value"],
        "\n".join(links[1:]),
        row["published_date"],
        row["collected_date"],
        row["independent_sources"],
        round(float(row["score"]), 3),
        "\n".join(
            f"{spec['product']} - {spec['attribute']}: {spec['value']}"
            for spec in row["product_specs"]
        ),
        "\n".join(row["highlights"]),
        "\n".join(
            f"{conflict['field']}: "
            + "; ".join(f"{item['value']} ({item['source_url']})" for item in conflict["values"])
            for conflict in row["contradictions"]
        ),
        config.pipeline.extraction["review_flag"] if row["flags"] else "",
        "; ".join(row["flag_reasons"] or row["flags"]),
    ]


def summary_lines(
    rows: list[dict[str, Any]],
    streams: dict[str, dict[str, Any]],
    config: Configuration,
    week: str,
) -> list[list[Any]]:
    labels = config.pipeline.dimension_labels
    dimensions = Counter(str(row["dimension"]) for row in rows)
    countries = Counter(str(row["country"]) for row in rows)
    return [
        [f"Kỳ tuần {week}", f"{len(rows)} tin"],
        [NOTICE],
        [],
        ["Số tin theo chiều thông tin"],
        ["Chiều thông tin", "Số tin"],
        *([label, dimensions[key]] for key, label in labels.items()),
        [],
        ["Số tin theo quốc gia"],
        ["Quốc gia", "Số tin"],
        *([country, count] for country, count in countries.most_common()),
        [],
        ["Theo luồng thu thập (lần thu thập gần nhất)"],
        ["Luồng", "Thu được", "Bị loại", "Còn lại", "Tỷ lệ bị loại (%)"],
        *(
            [
                stream,
                values["collected"],
                values["rejected"],
                values["kept"],
                values["rejected_rate"],
            ]
            for stream, values in sorted(streams.items())
        ),
    ]


def build_workbook(
    rows: list[dict[str, Any]],
    streams: dict[str, dict[str, Any]],
    config: Configuration,
    week: str,
    path: Path,
) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = STORIES_SHEET
    put(sheet, 1, 1, NOTICE)
    for column, header in enumerate(HEADERS, 1):
        put(sheet, 2, column, header).font = Font(bold=True)
    for index, row in enumerate(sorted(rows, key=lambda item: -float(item["score"])), 3):
        for column, value in enumerate(story_values(row, config), 1):
            cell = put(sheet, index, column, value)
            if column == LINK_COLUMN and str(value).startswith(("https://", "http://")):
                cell.hyperlink = str(value)
    sheet.freeze_panes = "A3"
    summary = workbook.create_sheet(SUMMARY_SHEET)
    for index, line in enumerate(summary_lines(rows, streams, config, week), 1):
        for column, value in enumerate(line, 1):
            put(summary, index, column, value)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path
