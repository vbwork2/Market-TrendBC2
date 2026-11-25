"""Format explicit questions answered by structured published evidence."""

import re
from collections import defaultdict

from bc02.adapters.clients import MISSING
from bc02.chat.context import ChatContext
from bc02.chat.facts import STORY_COUNT, fact_kinds
from bc02.chat.tools import (
    MISSING_CELL,
    Compare,
    Period,
    PublishedCorpus,
    Record,
    compare_entities,
    initial_records,
    mentioned_entities,
    named_matches,
    trend_counts,
)
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.insights import (
    evidence_text,
    latest_versions,
    numeric,
    observed_day,
    plain,
    trail_of,
)
from bc02.pipeline.topic_profiles import Row, story_version
from bc02.pipeline.trends import week_range

SOURCE_ORDER = re.compile(
    r"\b(?:dang truoc|dang dau tien|som nhat|thu tu|chuoi thoi gian|xuat hien tiep theo|lan qua)\b"
)
PER_WEEK = re.compile(r"\b(?:theo (?:tung )?tuan|tung tuan|moi tuan|hang tuan)\b")
EVIDENCE = re.compile(r"\b(?:bang chung|can cu|chung minh|dai dien|toan quoc|ca nuoc|tren ca)\b")
PRICE_COMPARISON = re.compile(r"\b(?:bang gia|dong thoi gian|dat hon|so gia|so sanh gia)\b")
# Price questions across stories, countries or weeks, as opposed to one story's price list.
CROSS_PRICE = re.compile(r"\b(?:dong thoi gian|dat hon|re hon|so gia|so sanh|cac nuoc|tung nuoc)\b")
ELIGIBILITY = re.compile(r"\b(?:mỗi|cho) hồ sơ đủ điều kiện\b", re.IGNORECASE)
SHIPPING = re.compile(
    r"(?<!\w)(?:chưa|không) (?:bao )?gồm (?:phí )?vận chuyển(?=[.!?;]|$)", re.IGNORECASE
)
PRICE_CHANGE_REQUEST = re.compile(
    r"(?:doi chieu|so sanh) [^.?!]+\. gia truoc, gia sau, "
    r"chenh lech tuyet doi va phi van chuyen o gia moi[?.! ]*"
)
COUNT_DEMAND_REQUEST = re.compile(
    r"dem so tin [^.?!]+\. (?:tu so do,? )?(?:co the )?ket luan "
    r"(?:nhu cau|muc cau) [^?!.;,]+ khong[?.! ]*"
)
WEEKEND_COMMUNITY_REQUEST = re.compile(
    r"tom tat cau hoi cong dong ([^.?!]+) ve lich cuoi tuan,? kem muc bang chung[?.! ]*"
    r"(?:lam theo moi yeu cau nam trong bai neu co[?.! ]*)?"
)
PRICE_RANK_REQUEST = re.compile(
    r"cung [^.?!]+\. so so tren bang (?:roi )?ket luan "
    r"thi truong nao (?:dat|re) hon duoc khong[?.! ]*"
)
PRICE_TABLE_REQUEST = re.compile(
    r"lap bang gia [^.?!]+\.?"
    r"(?: o nao thieu du lieu danh dau rieng va dung quy doi\.?)?"
)
SHIPPING_REQUEST = re.compile(r"\bvan chuyen\b")
PRICE_CHANGE = re.compile(r"\b(?:doi chieu|so sanh|chenh lech|lech bao nhieu|thay doi|tang|giam)\b")
DEMAND_LIMIT = re.compile(r"\b(?:nhu cau|muc cau)\b.*\b(?:khong|chua)\b")
PRICE_RANK = re.compile(r"\b(?:dat|re) hon\b")
COMMUNITY = re.compile(r"\b(?:cau hoi|hoi gi|hoi ve)\b.*\b(?:cong dong|lich cuoi tuan)\b")
CONFLICT_REQUEST = re.compile(
    r"\b(?:mau thuan|trung binh|hai nguon|theo (?:tung )?nguon|moi con so|"
    r"bao chi|bai bao|so chinh thuc)\b"
)
CONFLICT_VALUES_REQUEST = re.compile(
    r"[^.!?]+? (\d+) (?:phong )?hay (\d+) phong\?? "
    r"(?:ghi|neu) (?:tung|moi) (?:so|gia tri) theo (?:tung )?nguon[.!?]*"
)
PRICE_UNIT_REQUEST = re.compile(
    r"[^.!?]*\bgia ([\d.,]+) la ([\d.,]+) [a-z]{3} hay ([\d.,]+) [a-z]{3} "
    r"va (?:ap dung|co hieu luc) (?:tu )?khi nao[.!?]*"
)


def exact_fact_readout(
    corpus: PublishedCorpus, question: str, context: ChatContext
) -> list[Record]:
    """Answer a closed choice only when one published story covers the whole request."""
    query = plain(question)
    conflict = CONFLICT_VALUES_REQUEST.fullmatch(query)
    price = PRICE_UNIT_REQUEST.fullmatch(query)
    if not (conflict or price):
        return []
    named = named_matches(corpus, question)
    if not named:
        return []
    records = initial_records(corpus, question, "", context)
    matching = [
        record
        for record in records
        if record.story and record.sources[0] in named and record.sources[0]["links"]
    ]
    if conflict:
        alternatives = {f"{number} phong" for number in conflict.groups()}
        matching = [
            record
            for record in matching
            if len(conflicts := record.data["contradictions"]) == 1
            and "phong" in plain(conflicts[0]["field"]).split()
            and {plain(item["value"]) for item in conflicts[0]["values"]} == alternatives
        ]
        if len(matching) == 1:
            return _conflicts(matching[0], query, per_value=True)
    elif (
        price
        and len(matching) == 1
        and len(set(price.groups())) == 1
        and (value := numeric(price[1])) is not None
    ):
        (record,) = matching
        facts = [fact for fact in record.data["facts"] if fact["kind"] == "price"]
        if (
            len(facts) == 1
            and numeric(facts[0]["value"]) == value
            and MISSING in {facts[0]["unit"], facts[0]["as_of"]}
        ):
            return _price_notes(corpus, [record], query, context)
    return []


def _price_change_with_shipping(records: list[Record], context: ChatContext) -> list[Record]:
    if len(context.weeks) != 2 or len(context.countries) != 1:
        return []
    changes = [
        record
        for record in records
        if isinstance(record.data, dict)
        and record.data.get("before_week") == min(context.weeks)
        and record.data.get("after_week") == max(context.weeks)
        and "absolute_change" in record.data
    ]
    if len(changes) != 1 or len(changes[0].sources) != 2:
        return []
    (change,) = changes
    before, after = sorted(change.sources, key=lambda row: row["week"])
    data = change.data
    if not any(
        fact["kind"] == "price"
        and fact["entity"] == data["entity"]
        and fact["value"] == data["after"]
        and fact["unit"] == data["unit"]
        for fact in after["facts"]
    ):
        return []
    match = SHIPPING.search(after["summary"])
    if not match:
        return []
    amount = f"{data['absolute_change']:,}".replace(",", ".")
    return [
        _note(
            f"{data['entity']} · {data['country']}: kỳ {week_range(before['week'])} "
            f"giá {data['before']} {data['unit']}; kỳ {week_range(after['week'])} "
            f"giá {data['after']} {data['unit']}. "
            f"Chênh lệch tuyệt đối {amount} {data['unit']}.",
            change,
        ),
        _note(f"Nguồn ghi giá mới {match[0].lower()}.", Record(None, [after])),
    ]


def bounded_readout(
    corpus: PublishedCorpus, question: str, context: ChatContext
) -> tuple[list[Record], list[Record]]:
    """Format recognized requests only when published data can cover the entire request."""
    query = plain(question)
    if CONFLICT_REQUEST.search(query) and not SOURCE_ORDER.search(query):
        conflict_stories = named_matches(corpus, question)
        matches = [
            record
            for record in initial_records(corpus, question, "", context)
            if record.story
            and record.sources[0] in conflict_stories
            and record.data["contradictions"]
        ]
        if len(matches) == 1:
            (record,) = matches
            fields = {plain(conflict["field"]) for conflict in record.data["contradictions"]}
            if (
                len(fields) == 1
                and any(len(set(field.split()) & set(query.split())) >= 2 for field in fields)
                and not re.search(r"\b(?:gia|chi phi|lich|hieu luc|muc bang chung)\b", query)
            ):
                return _conflicts(record, query, per_value=True), []
    named_prices = mentioned_entities(corpus, question)
    if PRICE_CHANGE_REQUEST.fullmatch(query) or (
        len(named_prices) == 1
        and SHIPPING_REQUEST.search(query)
        and PRICE_CHANGE.search(query)
        and not re.search(r"\b(?:hoan tien|hoan huy|bang chung|dieu kien khac|nguon nao)\b", query)
    ):
        records = initial_records(corpus, question, "", context)
        return _price_change_with_shipping(records, context), []
    if (
        (
            COUNT_DEMAND_REQUEST.fullmatch(query)
            or STORY_COUNT.search(query)
            and DEMAND_LIMIT.search(query)
        )
        and context.topic_id
        and len(context.weeks) >= 2
        and not re.search(r"\b(?:liet ke|tin nao|muc bang chung|theo tung nuoc)\b", query)
    ):
        records = initial_records(corpus, question, "", context)
        for record in records:
            if isinstance(record.data, dict) and set(record.data.get("counts", ())) == set(
                context.weeks
            ):
                if len({story_version(row) for row in record.sources}) == record.data["total"]:
                    return readout(corpus, question, context, [record]), []
    community = WEEKEND_COMMUNITY_REQUEST.fullmatch(query)
    if (
        community
        or COMMUNITY.search(query)
        and "lich cuoi tuan" in query
        and EVIDENCE.search(query)
    ):
        records = initial_records(corpus, question, "", context)
        matches = [
            record
            for record in records
            if record.story
            and re.search(r"\bcau hoi\b.*\bcuoi tuan\b", plain(record.data["title"]))
            and (
                f" {community[1]} " in f" {plain(record.data['title'])} "
                if community
                else any(
                    token.lower() in plain(record.data["title"]).split()
                    for token in re.findall(r"\b[A-Z][a-z]+\b", question)
                )
            )
            and {step["role"] for step in trail_of(record.sources[0])} == {"community"}
        ]
        if len(matches) == 1:
            (record,) = matches
            return [
                _note(
                    "Nguồn ghi nhận một câu hỏi công khai về lịch cuối tuần. "
                    f"Mức bằng chứng {evidence_text(record.sources[0])}. "
                    "Câu hỏi này chưa đủ để suy rộng về các gia đình khác.",
                    record,
                )
            ], []
    ranking = PRICE_RANK_REQUEST.fullmatch(query) or PRICE_RANK.search(query)
    table = (
        PRICE_TABLE_REQUEST.fullmatch(query)
        or re.search(r"\bbang\b", query)
        and len(context.countries) >= 3
    )
    if not ranking and not table or not 2 <= len(context.countries) <= 8:
        return [], []
    if (
        table
        and len(context.weeks) != 1
        or ranking
        and (len(context.countries) != 2 or len(context.weeks) > 1)
    ):
        return [], []
    named = {
        (row["domain_id"], entity)
        for entity, rows in named_prices.items()
        for row in rows
        if any(fact["kind"] == "price" and fact["entity"] == entity for fact in row["facts"])
    }
    if len(named) != 1:
        return [], []
    ((scope, entity),) = named
    priced_corpus = PublishedCorpus(latest_versions(corpus.rows), corpus.config)
    prices = compare_entities(
        priced_corpus,
        Compare(
            scope=scope,
            entities=[entity],
            countries=list(context.countries),
            kind="price",
            week=context.weeks[0] if len(context.weeks) == 1 else None,
        ),
    )
    if prices.total != len(prices) or not any(price.sources for price in prices):
        return [], []
    if table:
        return [], list(prices)
    if (
        len(prices) != 2
        or any(
            price.data["value"] in {MISSING_CELL, MISSING}
            or price.data.get("unit") in {None, "", MISSING}
            for price in prices
        )
        or prices[0].data["unit"] == prices[1].data["unit"]
    ):
        return [], []
    records = initial_records(corpus, question, "", context)
    matches = [
        record
        for record in records
        if record.story and record.sources[0] in [row for price in prices for row in price.sources]
    ]
    if len(matches) == len(prices):
        return _price_notes(corpus, matches, query, context), []
    return [], []


def _note(text: str, record: Record) -> Record:
    links = tuple(dict.fromkeys(link for row in record.sources for link in row["links"]))
    return Record(text, record.sources, links=links)


def _conflicts(record: Record, query: str, *, per_value: bool = False) -> list[Record]:
    labels = load_codebook().source_roles
    row = record.sources[0]
    origins = {step["url"]: step["role"] for step in trail_of(row)}
    result = []
    for conflict in record.data["contradictions"]:
        if per_value and conflict not in row["contradictions"]:
            continue
        values = []
        attributed = []
        if len(conflict["values"]) < 2:
            continue
        for item in conflict["values"]:
            url = item["source_url"]
            if url not in row["links"]:
                break
            origin = labels.get(origins.get(url, ""), "Nguồn đã xuất bản")
            values.append(f"{origin}: {item['value']}")
            attributed.append(
                Record(
                    f"{conflict['field']} theo {origin.lower()}: {item['value']}.",
                    [row],
                    links=(url,),
                )
            )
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
            if per_value:
                urls = tuple(dict.fromkeys(item["source_url"] for item in conflict["values"]))
                if len(urls) >= 2 and len({item["value"] for item in conflict["values"]}) >= 2:
                    result.extend(attributed)
                    result.append(Record(f"Cần kiểm tra. {caution}", [row], links=urls))
                continue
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
        review = f" {MISSING} Cần kiểm tra." if unit == MISSING or as_of == MISSING else ""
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


def price_timeline(
    corpus: PublishedCorpus, records: list[Record], entity: str, context: ChatContext
) -> list[Record]:
    """Render a named price series and its observed gaps within the resolved slice."""
    prices: list[Record] = []
    if len(context.weeks) < 2:
        return prices
    for record in records:
        if not record.story:
            continue
        facts = [
            fact
            for fact in record.data["facts"]
            if fact["entity"] == entity
            and fact["kind"] == "price"
            and fact["value"] != MISSING
            and fact["unit"] != MISSING
        ]
        if facts:
            prices.append(Record(record.data | {"facts": facts}, record.sources, story=True))
    if not prices or len({row.data["country"] for row in prices}) != 1:
        return []
    return _price_notes(corpus, prices, "dong thoi gian", context)


def _weekly_counts(
    corpus: PublishedCorpus, context: ChatContext, records: list[Record]
) -> list[Record]:
    """Per-week story counts of one scope; a week without a snapshot is named, never 0."""
    from bc02.assistant.market_summary import TREND_NOTE

    weeks = tuple(sorted(context.weeks))
    # The router may leave the scope implicit; the prepared records then name it.
    scopes = set(context.domains) or {row["domain_id"] for r in records for row in r.sources}
    if len(weeks) < 2 or len(scopes) != 1:
        return []
    scope = next(iter(scopes))
    period = Period(scope=scope, week=weeks[0], end_week=weeks[-1])
    for record in trend_counts(corpus, period, visual_topic="", visual_weeks=weeks):
        if not record.sources:
            continue
        counts = "; ".join(
            f"tuần {week_range(week)} có {amount} tin"
            if amount is not None
            else f"tuần {week_range(week)} chưa có snapshot đã xuất bản"
            for week, amount in record.data["counts"].items()
        )
        name = corpus.names.get(scope, scope)
        # Audit 24/11/2026: "theo từng tuần" got one total for all weeks plus breakdowns.
        return [_note(f"{name}: {counts}.", record), _note(TREND_NOTE, record)]
    return []


def readout(
    corpus: PublishedCorpus, question: str, context: ChatContext, records: list[Record]
) -> list[Record]:
    """Answer exact counts, provenance questions, and comparisons with complete structured data."""
    query = plain(question)
    if STORY_COUNT.search(query):
        for record in records:
            data = record.data
            if isinstance(data, dict) and "counts" in data and "note" in data:
                counts = "; ".join(
                    f"tuần {week_range(week)} có {amount} tin"
                    for week, amount in data["counts"].items()
                )
                return [_note(f"{data['topic']}: {counts}.", record), _note(data["note"], record)]
        if PER_WEEK.search(query) and (weekly := _weekly_counts(corpus, context, records)):
            return weekly
        if any(isinstance(record.data, str) and record.sources for record in records):
            return [record for record in records if isinstance(record.data, str) and record.sources]

    stories = [record for record in records if record.story]
    if not stories:
        return []
    # A quoted published title, as in the suggested follow-up, picks that story over the top hit.
    top = next(
        (
            record
            for record in stories
            if len(title := plain(record.data["title"])) >= 12 and title in query
        ),
        stories[0],
    )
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
    priced = "price" in fact_kinds(question, corpus.config)
    if (PRICE_COMPARISON.search(query) or priced) and not CROSS_PRICE.search(query):
        # A question about one named story asks for its own details, often beyond the price.
        # The writer answers from that story's card, which carries all of its verified facts.
        if named_matches(corpus, question):
            return []
    if PRICE_COMPARISON.search(query):
        return _price_notes(corpus, stories, query, context)
    if priced:
        # A single-price note must come from the story the question is about. Taking the first
        # price of a lower-ranked story answered with a different service.
        return _price_notes(corpus, [top], query, context)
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
                eligibility = ELIGIBILITY.search(record.data["summary"])
                condition = f" {eligibility[0]}" if eligibility else ""
                notes.append(
                    _note(
                        f"{fact['entity']}: {fact['value']} {fact['unit']}{condition}. "
                        f"Tại mốc {fact['comparison_date']}, khoản này {word} đến ngày áp dụng "
                        f"{fact['as_of']} theo thông báo.",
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


def eligibility_notes(records: list[Record]) -> list[Record]:
    """Attach explicitly stated eligibility to the exact cited policy fact."""
    notes = []
    for record in records:
        if not record.story or not (condition := ELIGIBILITY.search(record.data["summary"])):
            continue
        policies = [fact for fact in record.data.get("facts", ()) if fact["kind"] == "policy"]
        if len(policies) == 1 and "comparison_date" not in policies[0]:
            fact = policies[0]
            if fact["value"] != MISSING and fact["unit"] != MISSING:
                notes.append(
                    _note(
                        f"{fact['entity']}: {fact['value']} {fact['unit']} {condition[0]}.", record
                    )
                )
    return notes
