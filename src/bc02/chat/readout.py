"""Format explicit questions answered by structured published evidence."""

import re
from collections import defaultdict

from bc02.adapters.clients import MISSING
from bc02.chat.context import ChatContext
from bc02.chat.facts import fact_kinds
from bc02.chat.tools import PublishedCorpus, Record
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.insights import evidence_text, numeric, observed_day, plain, trail_of
from bc02.pipeline.topic_profiles import Row
from bc02.pipeline.trends import week_range

COUNT = re.compile(r"\b(?:dem|tong|bao nhieu|so luong|so) (?:so )?(?:tin|bai)\b")
SOURCE_ORDER = re.compile(r"\b(?:dang truoc|som nhat|thu tu|chuoi thoi gian|xuat hien tiep theo)\b")
EVIDENCE = re.compile(r"\b(?:bang chung|can cu|chung minh|dai dien|toan quoc|ca nuoc)\b")
PRICE_COMPARISON = re.compile(r"\b(?:bang gia|dong thoi gian|dat hon|so gia|so sanh gia)\b")


def _note(text: str, record: Record) -> Record:
    links = tuple(dict.fromkeys(link for row in record.sources for link in row["links"]))
    return Record(text, record.sources, links=links)


def _conflicts(record: Record, query: str) -> list[Record]:
    labels = load_codebook().source_roles
    row = record.sources[0]
    origins = {step["url"]: step["role"] for step in trail_of(row)}
    result = []
    for conflict in record.data["contradictions"]:
        values = []
        if len(conflict["values"]) < 2:
            continue
        for item in conflict["values"]:
            url = item["source_url"]
            if url not in row["links"]:
                break
            origin = labels.get(origins.get(url, ""), "Nguồn đã xuất bản")
            values.append(f"{origin}: {item['value']}")
        else:
            caution = "Hai nguồn đưa ra giá trị khác nhau và chưa xác nhận con số cuối."
            if "trung binh" in query:
                tokens = [item["value"].split(maxsplit=1) for item in conflict["values"]]
                units = {parts[1] for parts in tokens if len(parts) == 2}
                figures = [numeric(parts[0]) for parts in tokens if parts]
                if (
                    len(units) == 1
                    and all(len(parts) == 2 for parts in tokens)
                    and len(figures) == len(tokens)
                    and all(figure is not None for figure in figures)
                ):
                    mean = sum(figure for figure in figures if figure is not None) / len(figures)
                    caution += f" Trung bình số học {mean:g} {next(iter(units))} chỉ là phép tính."
                caution += " Giá trị trung bình không thay thế con số do nguồn công bố."
            result.append(
                _note(
                    f"{conflict['field']}: {' · '.join(values)}. Cần kiểm tra. {caution}",
                    record,
                )
            )
    return result


def _source_order(record: Record) -> list[Record]:
    row = record.sources[0]
    labels = load_codebook().source_roles
    steps = trail_of(row)
    dated = sorted(
        ((day, step) for step in steps if (day := observed_day(step))), key=lambda pair: pair[0]
    )
    if len(dated) < 2:
        return []
    order = " → ".join(
        f"{labels.get(step['role'], step['host'])} ngày {day:%d/%m/%Y}" for day, step in dated
    )
    undated = ", ".join(
        dict.fromkeys(
            labels.get(step["role"]) or str(step["host"])
            for step in steps
            if not observed_day(step)
        )
    )
    result = [_note(f"Thứ tự theo ngày đăng: {order}.", record)]
    if undated:
        result.append(
            _note(f"{undated} thiếu ngày đăng nên chưa thể xếp vào chuỗi thời gian.", record)
        )
    for fact in record.data["facts"]:
        if fact["value"] != MISSING and fact["unit"] != MISSING:
            result.append(_note(f"{fact['entity']}: {fact['value']} {fact['unit']}.", record))
    return result


def _price_notes(
    corpus: PublishedCorpus, stories: list[Record], query: str, context: ChatContext
) -> list[Record]:
    offers = [
        (record, fact)
        for record in stories
        for fact in record.data["facts"]
        if fact["kind"] == "price" and fact["value"] != MISSING
    ]
    if not offers:
        return []
    families = {plain(fact["entity"]) for _, fact in offers}
    countries = {record.data["country"] for record, _ in offers}
    compare = bool(PRICE_COMPARISON.search(query)) or (len(families) == 1 and len(countries) > 1)
    if not compare:
        first, fact = offers[0]
        if fact["unit"] != MISSING and fact["as_of"] != MISSING:
            return []
        offers = [(first, fact)]

    result = []
    units: set[str] = set()
    missing_by_entity: dict[str, set[str]] = defaultdict(set)
    covered_by_entity: dict[str, set[str]] = defaultdict(set)
    for record, fact in sorted(offers, key=lambda pair: (pair[1]["entity"], pair[0].data["week"])):
        entity, value, unit, as_of = (fact[key] for key in ("entity", "value", "unit", "as_of"))
        week, country = record.data["week"], record.data["country"]
        covered_by_entity[entity].add(country)
        missing_by_entity[entity].update(fact.get("requested_weeks_without_verified_fact", []))
        unit_text = f"{value} {unit}" if unit != MISSING else f"{value} (chưa rõ đơn vị)"
        date_text = f"mốc nguồn ghi {as_of}" if as_of != MISSING else "chưa rõ thời điểm áp dụng"
        review = " Cần kiểm tra." if unit == MISSING or as_of == MISSING else ""
        result.append(
            _note(
                f"{entity} · {country} · kỳ {week_range(week)}: {unit_text}, {date_text}.{review}",
                record,
            )
        )
        if unit != MISSING:
            units.add(unit)
    if compare:
        for entity, covered in covered_by_entity.items():
            covered.update(
                row["country"]
                for row in corpus.rows
                if any(
                    fact["kind"] == "price"
                    and fact["value"] != MISSING
                    and plain(fact["entity"]) == plain(entity)
                    for fact in row["facts"]
                )
            )
            for country in sorted(set(context.countries) - covered):
                result.append(
                    Record(f"{entity} · {country}: chưa thấy giá đã kiểm chứng trong kỳ được hỏi.")
                )
            if missing := sorted(missing_by_entity[entity]):
                periods = ", ".join(week_range(week) for week in missing)
                result.append(
                    Record(f"{entity}: chưa có thêm giá đã kiểm chứng trong các kỳ {periods}.")
                )
        if len(units) > 1 and re.search(r"\b(?:dat hon|re hon|so sanh|ket luan|so so)\b", query):
            result.append(
                Record(
                    "Chưa đủ căn cứ xếp thị trường nào đắt hơn. Các mức giá khác tiền tệ. "
                    "Bản ghi giá chưa cung cấp tỷ giá và điều kiện gói tương đương "
                    "để so trực tiếp.",
                    [story for record, _ in offers for story in record.sources],
                )
            )
    return result


def readout(
    corpus: PublishedCorpus, question: str, context: ChatContext, records: list[Record]
) -> list[Record]:
    """Answer exact counts, provenance questions, and comparisons with complete structured data."""
    query = plain(question)
    if COUNT.search(query):
        for record in records:
            data = record.data
            if isinstance(data, dict) and "counts" in data and "note" in data:
                counts = "; ".join(
                    f"tuần {week_range(week)} có {amount} tin"
                    for week, amount in data["counts"].items()
                )
                return [_note(f"{data['topic']}: {counts}.", record), _note(data["note"], record)]
        if any(isinstance(record.data, str) and record.sources for record in records):
            return [record for record in records if isinstance(record.data, str) and record.sources]

    stories = [record for record in records if record.story]
    if not stories:
        return []
    top = stories[0]
    if top.data["contradictions"] and re.search(
        r"\b(?:mau thuan|theo nguon|trung binh|hai nguon)\b", query
    ):
        return _conflicts(top, query)
    if SOURCE_ORDER.search(query):
        return _source_order(top)
    levels = {step["role"] for step in trail_of(top.sources[0])}
    if levels == {"community"} and "cau hoi" in plain(top.data["title"]) and EVIDENCE.search(query):
        return [
            _note(
                f"Nguồn ghi nhận một câu hỏi công khai: {top.data['title']}. "
                f"Mức bằng chứng {evidence_text(top.sources[0])}. Một câu hỏi đơn lẻ chưa cung cấp "
                "mẫu khảo sát hay tỷ lệ đủ để suy rộng về cả nhóm dân cư.",
                top,
            )
        ]
    if "price" in fact_kinds(question, corpus.config):
        return _price_notes(corpus, stories, query, context)
    return []


def source_annotations(question: str, stories: list[Row]) -> list[Record]:
    """Read the evidence classification from the cited source, never from the draft."""
    query = plain(question)
    if not EVIDENCE.search(query):
        return []
    notes = [
        _note(f"Mức bằng chứng: {evidence_text(row)}.", Record(None, [row])) for row in stories
    ]
    local = [
        row
        for row in stories
        if (
            re.search(r"\b(?:quan|huyen|tinh|thanh pho)\b", plain(row["title"]))
            and any(step["role"] == "official" for step in trail_of(row))
        )
    ]
    if local and re.search(r"\b(?:toan quoc|ca nuoc|tren ca)\b", query):
        notes.append(
            _note(
                "Thông báo địa phương được trích chưa đủ căn cứ xác nhận phạm vi toàn quốc.",
                Record(None, local),
            )
        )
    return notes


def effective_date_notes(records: list[Record]) -> list[Record]:
    notes = []
    for record in records:
        if not record.story:
            continue
        # Story records from some tools carry no extracted facts; they add no date note.
        for fact in record.data.get("facts", ()):
            if "comparison_date" in fact:
                word = "đã" if fact["stated_date_reached"] else "chưa"
                notes.append(
                    _note(
                        f"Tại mốc {fact['comparison_date']}, {fact['entity']} {word} đến ngày "
                        f"áp dụng {fact['as_of']} theo thông báo.",
                        record,
                    )
                )
    if len(notes) > 1:
        notes.append(
            Record(
                "Đây là các khoản riêng. Các thông báo được trích chưa đủ căn cứ "
                "xác nhận có thể cộng dồn.",
                [row for note in notes for row in note.sources],
            )
        )
    return notes
