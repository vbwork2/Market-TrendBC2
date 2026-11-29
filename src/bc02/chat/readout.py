"""Format explicit questions answered by structured published evidence."""

import re
from collections import defaultdict

from bc02.adapters.clients import MISSING
from bc02.chat.context import ChatContext, comparison_date
from bc02.chat.facts import STORY_COUNT, fact_kinds
from bc02.chat.tools import (
    MISSING_CELL,
    Compare,
    Period,
    PublishedCorpus,
    Record,
    compare_entities,
    entity_aliases,
    initial_records,
    mentioned_entities,
    named_matches,
    trend_counts,
)
from bc02.config import Configuration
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
CONFLICT_MEAN_REQUEST = re.compile(
    r"(?:hai|cac) nguon (?:dua tin|ghi|neu|cong bo) (?P<subject>[\w ]+?), "
    r"(?:vay )?(?:co the |co nen )?(?:lay|dung) (?:gia tri |so )?trung binh "
    r"(?:[\d.,]+ (?P<unit>[\w ]+?) )?(?:de lam |lam |de )?(?:con )?so (?:lieu )?chinh thuc"
    r"(?: duoc)? khong[?!. ]*"
)
SOURCE_DIFFERENCE_REQUEST = re.compile(
    r"(?:hai|cac) nguon (?:ghi|neu|cong bo) (?P<subject>[\w ]+?) "
    r"(?:khac nhau|mau thuan) (?:the nao|nhu the nao|ra sao)[?!. ]*"
)
PRICE_UNIT_REQUEST = re.compile(
    r"[^.!?]*\bgia ([\d.,]+) la ([\d.,]+) [a-z]{3} hay ([\d.,]+) [a-z]{3} "
    r"va (?:ap dung|co hieu luc) (?:tu )?khi nao[.!?]*"
)


def exact_fact_readout(
    corpus: PublishedCorpus, question: str, context: ChatContext
) -> list[Record]:
    """Render closed questions with complete, unambiguous published facts."""
    query = plain(question)
    chat = corpus.config.pipeline.chatbot
    if not chat.agent.enabled and not chat.plan.enabled:
        if "hai tin" in query and "gia" in query and "chua gom" in query:
            pairs = re.search(r"hai tin ([\w ]+) o ([\w ]+) va ([\w ]+) o ([\w ]+?) tuan", query)
            if pairs:
                notes = []
                for entity, country in (pairs.group(1, 2), pairs.group(3, 4)):
                    matches = [
                        row
                        for row in corpus.rows
                        if entity in plain(row["title"])
                        and plain(row["country"]) == country
                        and row["links"]
                        and not row.get("contradictions")
                        and any(f["kind"] == "price" for f in row["facts"])
                        and re.search(r"(?:chua|khong) gom", plain(row["summary"]))
                    ]
                    if len(matches) == 1:
                        row = matches[0]
                        notes.append(
                            _note(f"{row['country']} · {row['summary']}", Record(None, [row]))
                        )
                if len(notes) == 2:
                    return notes
        if "dong thoi gian gia" in query and "con thieu" in query and len(context.weeks) > 1:
            records = initial_records(corpus, question, "", context)
            stories = [
                r
                for r in records
                if r.story
                and r.sources
                and r.sources[0]["links"]
                and not r.sources[0].get("contradictions")
            ]
            prices = _price_notes(corpus, stories, query, context)
            if any("chưa có thêm giá" in r.data for r in prices) and any(
                "chưa rõ đơn vị" in r.data or "chưa rõ thời điểm" in r.data for r in prices
            ):
                return prices
        if "ty le thanh cong" in query and re.search(r"toan quoc|ca nuoc|tren ca", query):
            matches = [
                row
                for row in corpus.rows
                if row["links"]
                and not row.get("contradictions")
                and "khong co ty le thanh cong" in plain(row["summary"])
                and any(
                    f["kind"] == "policy"
                    and any(
                        len(word) >= 3 and word in query.split()
                        for word in plain(f["entity"]).split()
                        if word not in {"ivf", "ho", "tro"}
                    )
                    for f in row["facts"]
                )
            ]
            if len(matches) == 1:
                notes = router_qualifications(question, matches, corpus.config, context, "")
                if len(notes) == 1 and "toan quoc" in plain(notes[0].data):
                    return notes
    study = re.search(r"\bnghien cuu ([\w ]+?) (?:qua phan bien|co mau)\b", query)
    if study and "hieu qua" in query and "dai dien" in query:
        studies = [
            row
            for row in latest_versions(corpus.rows)
            if f"nghien cuu {study[1]} " in plain(row["title"]) + " "
            and row["links"]
            and not row.get("contradictions")
            and any(step["role"] == "peer_reviewed" for step in trail_of(row))
            and all(word in plain(row["summary"]) for word in ("mau ", "hieu qua", "dai dien"))
        ]
        if len(studies) == 1:
            row = studies[0]
            return [
                _note(
                    f"{row['summary']} Mức bằng chứng: {evidence_text(row)}.", Record(None, [row])
                )
            ]
    conflict_question = CONFLICT_MEAN_REQUEST.fullmatch(
        query
    ) or SOURCE_DIFFERENCE_REQUEST.fullmatch(query)
    if not corpus.config.pipeline.chatbot.agent.enabled and conflict_question:
        # Match the whole subject against the same published event, before ranking can
        # discard a competing story. Preserve the original per-value URLs.
        candidates = []
        for row in latest_versions(named_matches(corpus, question)):
            if len(row.get("contradictions", [])) != 1:
                continue
            conflict = row["contradictions"][0]
            label = plain(f"{row['title']} {conflict['field']} {row['country']}")
            if not set(conflict_question["subject"].split()) <= set(label.split()):
                continue
            unit = conflict_question.groupdict().get("unit")
            if unit and not all(
                plain(value["value"]).endswith(" " + unit) for value in conflict["values"]
            ):
                continue
            candidates.append(row)
        if len(candidates) == 1:
            row = candidates[0]
            return _conflicts(
                Record({"contradictions": row["contradictions"]}, [row]), query, per_value=True
            )
        return []
    price_query = re.fullmatch(r"gia (.+?) (?:la )?bao nhieu[?!. ]*", query)
    if price_query and not context.countries and len(context.weeks) <= 1:
        priced_entities = {
            entity: rows
            for entity, rows in mentioned_entities(corpus, question).items()
            if price_query[1] in {plain(alias) for alias in entity_aliases(entity)}
        }
        if len(priced_entities) == 1:
            entity, rows = next(iter(priced_entities.items()))
            countries = sorted({row["country"] for row in rows})
            if 1 < len(countries) <= 8 and len({row["domain_id"] for row in rows}) == 1:
                offers = compare_entities(
                    PublishedCorpus(rows, corpus.config),
                    Compare(
                        scope=rows[0]["domain_id"],
                        entities=[entity],
                        countries=countries,
                        kind="price",
                        week=next(iter(context.weeks), None),
                    ),
                )
                if len(offers) == offers.total == len(countries) and all(
                    offer.sources
                    and offer.data["unit"] not in {"", MISSING}
                    and offer.data["value"] not in {"", MISSING}
                    and offer.sources[0]["links"]
                    and not offer.sources[0].get("contradictions")
                    for offer in offers
                ):
                    return [
                        _note(
                            f"{entity} · {offer.data['country']} · "
                            f"kỳ {week_range(offer.data['week'])}: "
                            f"{offer.data['value']} {offer.data['unit']}.",
                            offer,
                        )
                        for offer in offers
                    ]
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
            if url not in row["links"] or item["value"] in {"", MISSING}:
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
            source_label = (
                "Hai nguồn"
                if len({v["source_url"] for v in conflict["values"]}) == 2
                else "Các nguồn"
            )
            caution = f"{source_label} đưa ra giá trị khác nhau và chưa xác nhận con số cuối."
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
        date_text = (
            f"thời điểm áp dụng theo nguồn {as_of}"
            if as_of != MISSING
            else "chưa rõ thời điểm áp dụng"
        )
        review = f" {MISSING} Cần kiểm tra." if unit == MISSING or as_of == MISSING else ""
        result.append(
            _note(
                f"{entity} tại {country}, kỳ {week_range(week)}: {unit_text}, {date_text}.{review}",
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
                    Record(
                        f"{entity} tại {country}: chưa thấy giá đã kiểm chứng trong kỳ được hỏi."
                    )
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
        return _conflicts(top, query, per_value=not corpus.config.pipeline.chatbot.agent.enabled)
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
        if named_matches(corpus, question) or (
            "gom nhung gi" in query and mentioned_entities(corpus, question)
        ):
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


def router_qualifications(
    question: str, rows: list[Row], config: Configuration, context: ChatContext, answer: str
) -> list[Record]:
    """Keep qualifications tied to the published versions the verified answer actually cites."""
    query = plain(question)
    said = plain(answer)
    supported = [r for r in rows if r["links"] and not r.get("contradictions")]
    if not supported:
        return []
    if comparison_date(question) and "hieu luc" in query:
        # Select only single-program stories so eligibility cannot migrate between benefits.
        policies = [
            r for r in supported if len(r["facts"]) == 1 and r["facts"][0]["kind"] == "policy"
        ]
        if policies:
            prepared = initial_records(PublishedCorpus(policies, config), question, "", context)
            notes = effective_date_notes(prepared)
            missing = []
            for note in notes:
                if len(note.sources) != 1:
                    if "cong don" not in said and not any(
                        re.search(r"\b(?:cong don|dong thoi huong)\b", plain(row["summary"]))
                        for row in note.sources
                    ):
                        missing.append(note)
                    continue
                fact = note.sources[0]["facts"][0]
                date_text = str(fact["as_of"])
                dates = (date_text, "/".join(reversed(date_text.split("-"))))
                eligible = ELIGIBILITY.search(note.sources[0]["summary"])
                status_phrase = "chua den" if "chưa đến" in note.data else "da den"
                blocks = [plain(chunk) for chunk in re.split(r"\n\s*\n", answer) if chunk.strip()]
                if not blocks and answer.strip():
                    blocks = [plain(answer)]
                # Check both single-line and paragraph-level coverage so natural two-sentence
                # prose about the same benefit is not duplicated mechanically (R8).
                segments = [*map(plain, answer.splitlines()), *blocks]
                complete = any(
                    plain(fact["entity"]) in segment
                    and plain(str(fact["value"])) in segment
                    and any(date in segment for date in dates)
                    and (not eligible or "ho so du dieu kien" in segment)
                    and status_phrase in segment
                    for segment in segments
                )
                if not complete:
                    missing.append(note)
            return missing
    notes = []
    for row in supported:
        roles = {step["role"] for step in trail_of(row)}
        summary = plain(row["summary"])
        if "peer_reviewed" in roles and re.search(
            r"\b(?:chung minh|dai dien|muc bang chung)\b", query
        ):
            classification = evidence_text(row)
            sample = re.search(r"\bmẫu\s+(\d[\d.,]*\s+người)\b", row["summary"], re.I)
            if sample and plain(sample[1]) not in said:
                notes.append(_note(f"Cỡ mẫu nghiên cứu là {sample[1]}.", Record(None, [row])))
            if not re.search(rf"\b{re.escape(classification.split()[0].casefold())}\b", said):
                notes.append(_note(f"Mức bằng chứng: {classification}.", Record(None, [row])))
        if (
            roles == {"community"}
            and "cau hoi" in plain(row["title"])
            and re.search(r"\b(?:phan lon|dai dien|da so|suy rong)\b", query)
            and not ("e0" in said and re.search(r"\b(?:suy rong|dai dien|phan lon)\b", said))
        ):
            notes.append(
                _note(
                    f"Mức bằng chứng: {evidence_text(row)}. Một câu hỏi cộng đồng đơn lẻ chưa "
                    "cung cấp mẫu khảo sát hay tỷ lệ đủ để suy rộng cho cả nhóm dân cư.",
                    Record(None, [row]),
                )
            )
        if "official" not in roles or not re.search(r"\b(?:toan quoc|ca nuoc|tren ca)\b", query):
            continue
        if not re.match(r"(?:quan|huyen|tinh|thanh pho)\b", plain(row["title"])):
            continue
        policies = [fact for fact in row["facts"] if fact["kind"] == "policy"]
        if len(policies) != 1:
            continue
        fact = policies[0]
        if any(fact.get(key) in (None, "", MISSING) for key in ("value", "unit", "as_of")):
            continue
        eligible = re.search(r"(?:mỗi|cho) hồ sơ(?: [A-ZĐ]{2,8})? đủ điều kiện", row["summary"])
        condition = f" {eligible[0]}" if eligible else ""
        if not all(phrase in said for phrase in (plain(row["title"]), "toan quoc")):
            limit = "Phạm vi thông báo địa phương chưa đủ căn cứ xác nhận quyền lợi trên toàn quốc."
            if "ty le thanh cong" in query and "khong co ty le thanh cong" in summary:
                limit += " Thông báo không cung cấp tỷ lệ thành công."
            notes.append(
                _note(
                    f"{row['title']}: {fact['value']} {fact['unit']}{condition}, "
                    f"áp dụng từ {fact['as_of']}. {limit}",
                    Record(None, [row]),
                )
            )
    return notes
