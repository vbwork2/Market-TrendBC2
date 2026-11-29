"""BRD 3.2 workbook: Sheet 1 lists published stories by score, Sheet 2 summarizes the period.

Sheet 3 (user decision 15/11/2026) lists verified market facts and changed facts from the
same published snapshots.
"""

from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from bc02.assistant.market_summary import MARKET_HEADING
from bc02.config import Configuration
from bc02.delivery.sections import ReportSections
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import SIGNAL_NOTE, evidence_text, fact_changes, fact_rows
from bc02.pipeline.trends import week_range

NOTICE = "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."
STORIES_SHEET = "Danh sách tin"
SUMMARY_SHEET = "Tổng hợp kỳ"
FACTS_SHEET = "Số liệu thị trường"
ENTITIES_SHEET = "Thực thể"
EVIDENCE_HEADER = "Mức bằng chứng"
FACT_HEADERS = [
    "Scope",
    "Quốc gia",
    "Loại",
    "Thực thể",
    "Giá trị",
    "Đơn vị",
    "Thời điểm áp dụng",
    "Tin",
    "Kỳ",
    "Link nguồn",
    "Cần kiểm tra",
]
CHANGE_HEADERS = [
    "Scope",
    "Quốc gia",
    "Loại",
    "Thực thể",
    "Đơn vị",
    "Kỳ trước",
    "Giá trị trước",
    "Áp dụng trước",
    "Kỳ mới",
    "Giá trị mới",
    "Áp dụng mới",
    "Chiều",
    "Link nguồn mới",
]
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
    reasons = list(row["flag_reasons"] or row["flags"])
    if row.get("translation_pending"):
        reasons.append("Một phần nội dung đang chờ bản dịch tiếng Việt.")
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
        "; ".join(reasons),
    ]


def signal_lines(signals: list[dict[str, Any]], config: Configuration) -> list[list[Any]]:
    names = {pack.domain_id: pack.name for pack in config.domains}
    return [
        ["Điều đáng chú ý"],
        [SIGNAL_NOTE],
        ["Loại", "Scope", "Quốc gia", "Nội dung", "Độ chắc", "Nhóm nguồn", "Còn thiếu", "Link"],
        *(
            [
                item["kind"],
                names.get(item["domain_id"], item["domain_id"]),
                item["country"],
                item["headline"],
                item["certainty"],
                ", ".join(item["roles"]),
                item["gap"],
                item["links"][0] if item["links"] else "",
            ]
            for item in signals
        ),
        *([] if signals else [["Kỳ này chưa có mục nào đạt các quy tắc trên."]]),
        [],
    ]


def summary_lines(
    rows: list[dict[str, Any]],
    streams: dict[str, dict[str, Any]],
    config: Configuration,
    week: str,
    signals: list[dict[str, Any]] | None = None,
    sections: ReportSections | None = None,
) -> list[list[Any]]:
    labels = config.pipeline.dimension_labels
    dimensions = Counter(str(row["dimension"]) for row in rows)
    countries = Counter(str(row["country"]) for row in rows)
    extra = []
    if sections:
        for title, groups in (
            (MARKET_HEADING, sections.market),
            ("Tình hình chủ đề", sections.topics),
        ):
            if groups:
                extra.append([title])
                for heading, lines in groups:
                    extra.append([heading])
                    extra.extend([item["text"], "\n".join(item["links"])] for item in lines)
                extra.append([])
    return [
        [f"Tuần {week_range(week)}", f"{len(rows)} tin"],
        [NOTICE],
        [],
        *(signal_lines(signals, config) if signals is not None else []),
        *extra,
        ["Số tin theo chiều thông tin"],
        ["Chiều thông tin", "Số tin"],
        *([label, dimensions[key]] for key, label in labels.items()),
        [],
        ["Số tin theo quốc gia"],
        ["Quốc gia", "Số tin"],
        *([country, count] for country, count in countries.most_common()),
        [],
        ["Theo luồng thu thập"],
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
        *([] if streams else [["Chưa có dữ liệu thu thập cho báo cáo này"]]),
    ]


def write_table(
    sheet: Worksheet, start: int, headers: list[str], lines: list[list[Any]], link: int
) -> int:
    """Write a bold header and rows from row `start`; return the next free row."""
    for column, header in enumerate(headers, 1):
        put(sheet, start, column, header).font = Font(bold=True)
    for index, line in enumerate(lines, start + 1):
        for column, value in enumerate(line, 1):
            cell = put(sheet, index, column, value)
            if column == link and str(value).startswith(("https://", "http://")):
                cell.hyperlink = str(value)
    return start + len(lines) + 1


def facts_sheet(
    sheet: Worksheet,
    rows: list[dict[str, Any]],
    history: list[dict[str, Any]],
    config: Configuration,
) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    review = config.pipeline.extraction["review_flag"]
    scopes = {row["domain_id"] for row in rows}
    extra = config.pipeline.delivery.extra_sections
    entities = load_entities(config) if extra else None
    facts = fact_rows(rows, names, entities)
    put(sheet, 1, 1, NOTICE)
    put(sheet, 2, 1, "Số liệu đã kiểm chứng trong các tin của file; không quy đổi tiền tệ.")
    following = write_table(
        sheet,
        3,
        FACT_HEADERS + (["Thực thể chuẩn", EVIDENCE_HEADER] if extra else []),
        [
            [
                fact["scope"],
                fact["country"],
                fact["kind_label"],
                fact["entity"],
                fact["value"],
                fact["unit"],
                fact["as_of"],
                fact["title"],
                week_range(fact["week"]),
                fact["url"],
                review if fact["flagged"] or fact["incomplete"] else "",
                *([fact.get("entity_name", ""), fact["evidence"]] if extra else []),
            ]
            for fact in facts
        ],
        FACT_HEADERS.index("Link nguồn") + 1,
    )
    if not facts:
        put(sheet, following, 1, "Các tin trong file chưa có số liệu đã kiểm chứng.")
        following += 1
    changes = [
        item
        for item in fact_changes(history, names, entities=entities)
        if item["domain_id"] in scopes
    ]
    put(sheet, following + 1, 1, "Số liệu thay đổi giữa các kỳ").font = Font(bold=True)
    end = write_table(
        sheet,
        following + 2,
        CHANGE_HEADERS,
        [
            [
                item["scope"],
                item["country"],
                item["kind_label"],
                item["entity"],
                item["unit"],
                week_range(item["before_week"]),
                item["before"],
                item["before_as_of"],
                week_range(item["after_week"]),
                item["after"],
                item["after_as_of"],
                item["direction"] or "Không so sánh số",
                item["row"]["links"][0] if item["row"]["links"] else "",
            ]
            for item in changes
        ],
        CHANGE_HEADERS.index("Link nguồn mới") + 1,
    )
    if not changes:
        put(sheet, end, 1, "Chưa ghi nhận số liệu thay đổi so với kỳ trước.")
    sheet.freeze_panes = "A4"


def entities_sheet(
    sheet: Worksheet,
    rows: list[dict[str, Any]],
    history: list[dict[str, Any]],
    config: Configuration,
) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    catalog = load_entities(config)
    kinds = {entity.id: entity.kind for entity in catalog.entities}
    review = config.pipeline.extraction["review_flag"]
    facts = [fact for fact in fact_rows(rows, names, catalog) if fact.get("entity_id")]
    put(sheet, 1, 1, NOTICE)
    if not facts:
        put(sheet, 2, 1, "Chưa có số liệu khớp thực thể đã theo dõi")
        return
    end = write_table(
        sheet,
        3,
        [
            "Thực thể",
            "Loại",
            "Quốc gia",
            "Loại số liệu",
            "Giá trị",
            "Đơn vị",
            "Thời điểm",
            "Kỳ",
            "Link nguồn",
            "Cờ",
        ],
        [
            [
                fact["entity_name"],
                kinds[fact["entity_id"]],
                fact["country"],
                fact["kind_label"],
                fact["value"],
                fact["unit"],
                fact["as_of"],
                week_range(fact["week"]),
                fact["url"],
                review if fact["flagged"] or fact["incomplete"] else "",
            ]
            for fact in sorted(facts, key=lambda item: (item["entity_name"], item["country"]))
        ],
        9,
    )
    put(sheet, end + 1, 1, "Số liệu thay đổi theo thực thể").font = Font(bold=True)
    changes = [
        item for item in fact_changes(history, names, entities=catalog) if item.get("entity_id")
    ]
    if not changes:
        put(sheet, end + 2, 1, "Chưa ghi nhận số liệu thay đổi theo thực thể.")
        return
    write_table(
        sheet,
        end + 2,
        [
            "Thực thể",
            "Quốc gia",
            "Loại số liệu",
            "Giá trị trước",
            "Giá trị mới",
            "Đơn vị",
            "Kỳ trước",
            "Kỳ mới",
            "Link nguồn mới",
            "Link nguồn trước",
        ],
        [
            [
                item["entity"],
                item["country"],
                item["kind_label"],
                item["before"],
                item["after"],
                item["unit"],
                week_range(item["before_week"]),
                week_range(item["after_week"]),
                next(iter(item["row"]["links"]), ""),
                next(iter(item["previous"]["links"]), ""),
            ]
            for item in changes
        ],
        9,
    )


def build_workbook(
    rows: list[dict[str, Any]],
    streams: dict[str, dict[str, Any]],
    config: Configuration,
    week: str,
    path: Path,
    *,
    history: list[dict[str, Any]] | None = None,
    signals: list[dict[str, Any]] | None = None,
    sections: ReportSections | None = None,
) -> Path:
    """`history` holds earlier published snapshots for changed facts; defaults to `rows`."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = STORIES_SHEET
    put(sheet, 1, 1, NOTICE)
    extra = config.pipeline.delivery.extra_sections
    for column, header in enumerate(HEADERS + ([EVIDENCE_HEADER] if extra else []), 1):
        put(sheet, 2, column, header).font = Font(bold=True)
    for index, row in enumerate(sorted(rows, key=lambda item: -float(item["score"])), 3):
        values = story_values(row, config) + ([evidence_text(row)] if extra else [])
        for column, value in enumerate(values, 1):
            cell = put(sheet, index, column, value)
            if column == LINK_COLUMN and str(value).startswith(("https://", "http://")):
                cell.hyperlink = str(value)
    sheet.freeze_panes = "A3"
    summary = workbook.create_sheet(SUMMARY_SHEET)
    for index, line in enumerate(
        summary_lines(rows, streams, config, week, signals, sections if extra else None), 1
    ):
        for column, value in enumerate(line, 1):
            put(summary, index, column, value)
    facts_sheet(workbook.create_sheet(FACTS_SHEET), rows, history or rows, config)
    if extra:
        entities_sheet(workbook.create_sheet(ENTITIES_SHEET), rows, history or rows, config)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path
