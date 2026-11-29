"""Read-only corpus diagnostics and reproducible review samples; no network or AI calls."""

import csv
import hashlib
import json
import random
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, create_engine, func, inspect, select
from sqlalchemy.engine import make_url

from bc02.config import Configuration
from bc02.db.models import CrawlRun, CrawlUrl, RawDocument, SourceRow
from bc02.pipeline.processing import canonicalize, shingles
from bc02.pipeline.topics import normalize

EDA_VERSION = "corpus-diagnostics-v1"
DISCLAIMER = (
    "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc, không phải tư vấn y khoa hay chiến lược."
)
MISSING = "[Chưa có thông tin]"


def readonly_engine(url: str, *, connect_timeout: int | None = None) -> Engine:
    """Open existing SQLite files without creating or migrating them."""
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        path = Path(parsed.database or "").resolve()
        if not path.is_file():
            raise ValueError("EDA requires an existing database; no file was created")
        uri = path.as_uri() + "?mode=ro"
        return create_engine("sqlite://", creator=lambda: sqlite3.connect(uri, uri=True))
    if parsed.get_backend_name() != "postgresql":
        raise ValueError("EDA supports SQLite and PostgreSQL only")
    if connect_timeout is not None:
        parsed = parsed.update_query_dict({"connect_timeout": str(connect_timeout)})
    return create_engine(parsed)


def parse_date(value: Any) -> datetime | None:
    if not value or value == MISSING:
        return None
    try:
        date = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None
    return date.replace(tzinfo=UTC) if date.tzinfo is None else date.astimezone(UTC)


def missing(value: Any) -> bool:
    return value is None or not str(value).strip() or value == MISSING


def percentile(values: list[int], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    return round(ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower), 2)


def distribution(values: list[int]) -> dict[str, Any]:
    return {
        "n": len(values),
        "p10": percentile(values, 0.1),
        "p50": percentile(values, 0.5),
        "p90": percentile(values, 0.9),
    }


def context(text: str, terms: list[str], limit: int) -> str:
    """Return at most one short keyword window, never a complete short document."""
    body = normalize(text)
    if len(body) <= limit:
        return ""
    positions = [body.find(normalize(term)) for term in terms if term]
    found = [position for position in positions if position >= 0]
    if not found:
        return ""
    start = max(0, min(found) - limit // 2)
    return body[start : start + limit]


def safe_cell(value: Any) -> Any:
    # CSV files may be opened in Excel; source titles must remain literal text.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(path: Path, columns: list[str], rows: Iterable[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: safe_cell(value) for key, value in row.items() if key in columns})


def load_snapshot(engine: Engine) -> dict[str, Any]:
    """Use one read-only transaction, including on old databases without a frontier."""
    with engine.connect() as connection:
        sqlite = engine.dialect.name == "sqlite"
        previous = connection.exec_driver_sql("PRAGMA query_only").scalar() if sqlite else None
        try:
            if sqlite:
                connection.exec_driver_sql("PRAGMA query_only = ON")
                # sqlite3's legacy mode does not start a snapshot for SELECT by itself.
                connection.exec_driver_sql("BEGIN")
            else:
                connection.exec_driver_sql(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            tables = set(inspect(connection).get_table_names())
            required = {"raw_documents", "crawl_runs", "sources"}
            if not required <= tables:
                raise ValueError("EDA requires existing collection tables; migration was not run")
            runs = {
                row.id: dict(row)
                for row in connection.execute(select(CrawlRun.__table__)).mappings()
                if not row.fixture
            }
            sources = {
                row.id: dict(row)
                for row in connection.execute(select(SourceRow.__table__)).mappings()
            }
            documents = [
                dict(row)
                for row in connection.execute(
                    select(RawDocument.__table__).order_by(RawDocument.id)
                ).mappings()
                if row.run_id in runs
            ]
            frontier = (
                [
                    dict(row)
                    for row in connection.execute(select(CrawlUrl.__table__)).mappings()
                    if row.run_id in runs
                ]
                if "crawl_urls" in tables
                else []
            )
            counts = {
                table: connection.scalar(select(func.count()).select_from(RawDocument.__table__))
                if table == "raw_documents"
                else connection.exec_driver_sql(f"SELECT COUNT(*) FROM {table}").scalar()
                for table in ("raw_documents", "articles", "stories", "story_domains")
                if table in tables
            }
            return {
                "runs": runs,
                "sources": sources,
                "documents": documents,
                "frontier": frontier,
                "tables": tables,
                "db_counts_all_modes": counts,
            }
        finally:
            connection.rollback()
            if sqlite:
                connection.exec_driver_sql(f"PRAGMA query_only = {int(previous or 0)}")
                connection.rollback()


def review_samples(
    documents: list[dict[str, Any]], config: Configuration
) -> tuple[list[dict[str, Any]], Counter[tuple[str, str, str]]]:
    settings = config.pipeline.eda
    samples: list[dict[str, Any]] = []
    frequencies: Counter[tuple[str, str, str]] = Counter()
    for pack in config.domains:
        if pack.status != "active":
            continue
        strata: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for document in documents:
            assessment = document["assessment"]
            scope = assessment.get("scopes", {}).get(pack.domain_id, {})
            status = scope.get("status", "unassessed")
            # Global age/length/date restrictions override a lexical match in one scope.
            if assessment.get("reasons") and any(
                reason
                in {
                    "too_old",
                    "too_short",
                    "invalid_url",
                    "listing_page",
                    "blocked_url",
                    "invalid_date",
                }
                for reason in assessment["reasons"]
            ):
                status = assessment.get("status", "unassessed")
            strata[(document["cohort"], status)].append(document)
            for kind, values in (
                ("scope_term", scope.get("scope_terms", [])),
                ("signal_category", scope.get("signals", [])),
                ("reason", [scope["reason"]] if scope.get("reason") else []),
            ):
                frequencies.update((pack.domain_id, kind, str(value)) for value in values)
        for (cohort, status), pool in sorted(strata.items()):
            selected = pool
            if status == "excluded":
                selected = random.Random(
                    f"{settings.random_seed}:{pack.domain_id}:{cohort}"
                ).sample(pool, min(len(pool), settings.excluded_samples_per_scope))
            for document in selected:
                scope = document["assessment"].get("scopes", {}).get(pack.domain_id, {})
                terms = scope.get("scope_terms", [])
                samples.append(
                    {
                        key: document[key]
                        for key in (
                            "document_id",
                            "content_hash",
                            "source_id",
                            "language",
                            "published",
                            "collected",
                            "url",
                            "title",
                            "cohort",
                        )
                    }
                    | {
                        "scope": pack.domain_id,
                        "rule_status": status,
                        "rule_reasons": ";".join(document["assessment"].get("reasons", [])),
                        "rule_version": document["assessment"].get("version", ""),
                        "rule_signature": document["assessment"].get("signature", ""),
                        "scope_terms": ";".join(terms),
                        "signals": ";".join(scope.get("signals", [])),
                        "context": context(document["text"], terms, settings.context_chars),
                        "sampling_reason": f"{cohort}:{status}",
                        "stratum_n": len(pool),
                        "selection_probability": len(selected) / len(pool),
                        "random_seed": settings.random_seed,
                        "human_relevance": "",
                        "human_evidence": "",
                        "annotator": "",
                        "event_id": "",
                        "split": "",
                        "rubric_version": "",
                    }
                )
    return samples, frequencies


def ledger_coverage(runs: dict[str, Any], directory: Path) -> list[dict[str, Any]]:
    """Reconcile per-poll decisions with stored counters without exposing log contents."""
    results = []
    root = directory.resolve()
    for run_id, run in sorted(runs.items()):
        sources = (run["metrics"] or {}).get("sources", {})
        if not sources:
            continue
        path = (root / f"{run_id}.links.jsonl").resolve()
        if not path.is_relative_to(root):
            continue
        counts: Counter[str] = Counter()
        invalid = 0
        versions: set[str] = set()
        if path.is_file():
            with path.open(encoding="utf-8") as file:
                for line in file:
                    try:
                        row = json.loads(line)
                        if row["run_id"] != run_id or row["source_id"] not in sources:
                            raise ValueError("Ledger provenance mismatch")
                        counts[row["source_id"]] += 1
                        versions.add(row["rule_version"])
                    except (ValueError, KeyError, TypeError):
                        invalid += 1
        for source_id, stats in sources.items():
            expected = stats.get("discovered")
            available = path.is_file()
            results.append(
                {
                    "run_id": run_id,
                    "source_id": source_id,
                    "available": available,
                    "expected": expected,
                    "records": counts[source_id] if available else None,
                    "matches": counts[source_id] == expected and invalid == 0
                    if available and expected is not None
                    else None,
                    "invalid_lines": invalid,
                    "rule_versions": sorted(versions),
                }
            )
    return results


def analyze(snapshot: dict[str, Any], config: Configuration, now: datetime) -> dict[str, Any]:
    settings = config.pipeline.eda
    runs = snapshot["runs"]
    documents = []
    quality: dict[tuple[str, str, str, str], Counter[str]] = defaultdict(Counter)
    lengths: dict[tuple[str, str], list[int]] = defaultdict(list)
    statuses: Counter[str] = Counter()
    cohorts: Counter[str] = Counter()
    for raw in snapshot["documents"]:
        details = raw["details"] or {}
        collected = parse_date(runs[raw["run_id"]]["started_at"])
        assert collected is not None
        cohort = (
            "legacy"
            if collected.astimezone(ZoneInfo(config.pipeline.timezone)).date()
            < settings.legacy_before
            else "metadata_incomplete"
            if any(missing(details.get(field)) for field in ("title", "published", "language"))
            else "unassigned"
        )
        source = snapshot["sources"].get(raw["source_id"], {})
        assessment = details.get("relevance_filter") or {}
        document = {
            "document_id": raw["id"],
            "content_hash": raw["content_hash"],
            "source_id": raw["source_id"],
            "language": details.get("language") or MISSING,
            "published": details.get("published") or "",
            "collected": collected.isoformat(),
            "url": raw["canonical_url"],
            "title": str(details.get("title") or "")[:500],
            "cohort": cohort,
            "text": raw["text"],
            "assessment": assessment,
        }
        documents.append(document)
        cohorts[cohort] += 1
        statuses[assessment.get("status", "unassessed")] += 1
        group = quality[
            (raw["source_id"], source.get("stream", MISSING), document["language"], cohort)
        ]
        group["documents"] += 1
        for field in ("title", "published", "language", "region"):
            group[f"missing_{field}"] += int(missing(details.get(field)))
        published = parse_date(details.get("published"))
        group["invalid_date"] += int(not missing(details.get("published")) and published is None)
        group["future_date"] += int(published is not None and published > now)
        group["empty"] += int(not raw["text"].strip())
        group["too_short"] += int(len(raw["text"]) < config.pipeline.prefilter["min_chars"])
        group["unassessed"] += int(not assessment)
        lengths[(cohort, document["language"])].append(len(raw["text"]))
    exact: dict[tuple[str, str], list[str]] = defaultdict(list)
    for document in documents:
        try:
            url = canonicalize(document["url"])
        except ValueError:
            url = document["url"]
        exact[("canonical_url", url)].append(document["document_id"])
        exact[("content_hash", document["content_hash"])].append(document["document_id"])
    duplicate_groups = [
        {"kind": kind, "document_ids": ids} for (kind, _), ids in exact.items() if len(ids) > 1
    ]
    subset = random.Random(settings.random_seed).sample(
        documents, min(len(documents), settings.near_duplicate_documents)
    )
    vectors = {
        row["document_id"]: shingles(
            row["text"][: settings.near_duplicate_max_chars], settings.shingle_size
        )
        for row in subset
        if row["text"].strip()
    }
    near_duplicates = []
    for first, second in combinations(sorted(vectors), 2):
        left, right = vectors[first], vectors[second]
        # Cardinality bounds avoid expensive intersections for clearly different lengths.
        if (
            min(len(left), len(right)) / max(len(left), len(right))
            < settings.near_duplicate_threshold
        ):
            continue
        similarity = len(left & right) / len(left | right)
        if similarity >= settings.near_duplicate_threshold:
            near_duplicates.append(
                {"first": first, "second": second, "jaccard": round(similarity, 4)}
            )
    frontier: Counter[tuple[str, str, str]] = Counter(
        (row["source_id"], row["stream"], row["status"]) for row in snapshot["frontier"]
    )
    funnel = []
    for run_id, run in runs.items():
        for source_id, stats in (run["metrics"] or {}).get("sources", {}).items():
            source = (run["config"] or {}).get("sources", {}).get("sources", [])
            saved_source: dict[str, Any] = next(
                (item for item in source if item.get("id") == source_id), {}
            )
            funnel.append(
                {
                    "run_id": run_id,
                    "run_status": run["status"],
                    "started_at": str(run["started_at"]),
                    "source_id": source_id,
                    "stream": stats.get(
                        "stream", snapshot["sources"].get(source_id, {}).get("stream", MISSING)
                    ),
                    "source_languages": ";".join(saved_source.get("languages", [])) or MISSING,
                    **{key: stats.get(key) for key in FUNNEL_COUNTERS},
                    "error_present": bool(stats.get("error")),
                }
            )
    samples, frequencies = review_samples(documents, config)
    return {
        "version": EDA_VERSION,
        "generated_at": now.isoformat(),
        "config_hash": hashlib.sha256(config.model_dump_json().encode()).hexdigest(),
        "legacy_before": settings.legacy_before.isoformat(),
        "live_documents": len(documents),
        "db_counts_all_modes": snapshot["db_counts_all_modes"],
        "cohorts": dict(cohorts),
        "saved_filter_statuses": dict(statuses),
        "run_statuses": dict(Counter(row["status"] for row in runs.values())),
        "runs_needing_review": [
            {"run_id": run_id, "status": row["status"], "started_at": str(row["started_at"])}
            for run_id, row in runs.items()
            if row["status"] in {"running", "failed", "interrupted", "partial"}
        ],
        "quality": [
            dict(zip(("source_id", "stream", "language", "cohort"), key, strict=True))
            | dict(counts)
            for key, counts in sorted(quality.items())
        ],
        "lengths": [
            {"cohort": cohort, "language": language, **distribution(values)}
            for (cohort, language), values in sorted(lengths.items())
        ],
        "exact_duplicate_groups": duplicate_groups,
        "near_duplicates": {
            "sample_n": len(subset),
            "corpus_n": len(documents),
            "max_chars": settings.near_duplicate_max_chars,
            "threshold": settings.near_duplicate_threshold,
            "pairs": near_duplicates,
        },
        "frontier_available": "crawl_urls" in snapshot["tables"],
        "frontier_unique_links": len(snapshot["frontier"]),
        "frontier": [
            {"source_id": source, "stream": stream, "status": status, "links": count}
            for (source, stream, status), count in sorted(frontier.items())
        ],
        "funnel": funnel,
        "ledger_coverage": ledger_coverage(runs, settings.crawl_dir),
        "filter_frequencies": [
            {"scope": scope, "kind": kind, "value": value, "documents": count}
            for (scope, kind, value), count in sorted(frequencies.items())
        ],
        "review_samples": samples,
        "disclaimer": DISCLAIMER,
        "limitations": [
            "Kiểm tra kho hiện có, chưa phải corpus C0 hoặc nghiệm thu chất lượng.",
            "candidate/review/excluded là luật đã lưu, không phải nhãn người; "
            "không replay luật theo ngày mới.",
            "Legacy và thiếu metadata được tách; không suy ra chất lượng nguồn "
            "từ metadata thiếu của lượt cũ.",
            "Phễu theo lượt là số lần xử lý, có thể gồm retry; không cộng thành số URL duy nhất.",
            "Frontier là trạng thái mới nhất; không khôi phục quyết định từng lượt lịch sử "
            "khi chưa có ledger.",
            "Ngôn ngữ nguồn trong phễu là cấu hình tại lượt chạy, "
            "không phải ngôn ngữ được nhận diện từng link.",
            "Gần trùng chỉ trên mẫu và phần văn bản giới hạn; "
            "không phải số sự kiện trùng toàn kho.",
            "Mẫu gán nhãn phân tầng theo cohort/scope/trạng thái; "
            "phải dùng xác suất chọn khi ước lượng toàn kho.",
            "Chưa có nhãn người, nên chưa tính precision/recall; "
            "chưa đủ lịch sử để kết luận xu hướng.",
        ],
    }


FUNNEL_COUNTERS = [
    "discovered",
    "seen",
    "retried",
    "too_old",
    "off_topic",
    "topic_candidates",
    "fetch_attempts",
    "fetched",
    "new",
    "duplicates",
    "too_short",
    "failed",
    "feeds_failed",
]
QUALITY_COLUMNS = [
    "source_id",
    "stream",
    "language",
    "cohort",
    "documents",
    "missing_title",
    "missing_published",
    "missing_language",
    "missing_region",
    "invalid_date",
    "future_date",
    "empty",
    "too_short",
    "unassessed",
]
REVIEW_COLUMNS = [
    "document_id",
    "content_hash",
    "source_id",
    "language",
    "published",
    "collected",
    "url",
    "title",
    "cohort",
    "scope",
    "rule_status",
    "rule_reasons",
    "rule_version",
    "rule_signature",
    "scope_terms",
    "signals",
    "context",
    "sampling_reason",
    "stratum_n",
    "selection_probability",
    "random_seed",
    "human_relevance",
    "human_evidence",
    "annotator",
    "event_id",
    "split",
    "rubric_version",
]


def run_eda(
    engine: Engine,
    config: Configuration,
    output_dir: Path | None = None,
    now: datetime | None = None,
) -> Path:
    """Write local metadata reports without changing the database or publication state."""
    now = parse_date(now or datetime.now(UTC))
    assert now is not None
    report = analyze(load_snapshot(engine), config, now)
    # Preserve earlier reports, including reports for another database on the same day.
    directory = (
        (output_dir or config.pipeline.eda.output_dir)
        / now.astimezone(ZoneInfo(config.pipeline.timezone)).strftime("%Y-%m-%d")
        / now.strftime("%H%M%S-%f")
    )
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_csv(directory / "quality.csv", QUALITY_COLUMNS, report["quality"])
    write_csv(
        directory / "funnel.csv",
        [
            "run_id",
            "run_status",
            "started_at",
            "source_id",
            "stream",
            "source_languages",
            *FUNNEL_COUNTERS,
            "error_present",
        ],
        report["funnel"],
    )
    write_csv(
        directory / "frontier.csv", ["source_id", "stream", "status", "links"], report["frontier"]
    )
    write_csv(directory / "review_samples.csv", REVIEW_COLUMNS, report["review_samples"])
    write_csv(
        directory / "filter_frequencies.csv",
        [
            "scope",
            "kind",
            "value",
            "documents",
        ],
        report["filter_frequencies"],
    )
    lines = [
        "# EDA kho thu thập BC02",
        "",
        DISCLAIMER,
        "",
        "Báo cáo thống kê chỉ đọc; lệnh này không chạy AI.",
        "",
        f"Ngày tạo: {now.isoformat()}. Phiên bản: {EDA_VERSION}.",
        "",
        f"Bài thật: {report['live_documents']}; phân cohort: `{json.dumps(report['cohorts'])}`.",
        f"Trạng thái lọc đã lưu: `{json.dumps(report['saved_filter_statuses'])}`.",
        f"Lượt thật: `{json.dumps(report['run_statuses'])}`.",
        f"Frontier có sẵn: {report['frontier_available']}; "
        f"URL duy nhất: {report['frontier_unique_links']}.",
        f"Nhóm trùng URL/hash: {len(report['exact_duplicate_groups'])}; cặp gần trùng trong mẫu: "
        f"{len(report['near_duplicates']['pairs'])}; "
        f"số bài được xét: {report['near_duplicates']['sample_n']}.",
        "",
        "## Chất lượng metadata",
        "",
        "| Trường | Thiếu / bài thật |",
        "| --- | --- |",
    ]
    for field in ("title", "published", "language", "region"):
        count = sum(row.get(f"missing_{field}", 0) for row in report["quality"])
        lines.append(f"| {field} | {count}/{report['live_documents']} |")
    lines.extend(
        [
            "",
            "Chi tiết: quality.csv, funnel.csv (theo lượt), frontier.csv (URL duy nhất), "
            "filter_frequencies.csv và summary.json.",
            "",
            "## Việc tiếp theo",
            "",
            "- Rà các lượt cần kiểm tra trong summary.json; EDA không tự sửa trạng thái lượt chạy.",
            "- Chấm review_samples.csv theo rubric: "
            "nhãn người/evidence/người chấm/event/split còn để trống. "
            "Hai scope có thể chứa cùng một bài; đây là lượt chấm, không phải sự kiện độc lập.",
            "- Đối chiếu bài gốc qua link; trích đoạn ngắn chỉ giúp kiểm tra từ khóa, "
            "không đủ chấm toàn bài.",
            "- Kiểm tra extractor/ngày ở A2 sau khi có nhãn; "
            "chưa có số đo để đổi nguồn, luật hoặc gate.",
            "",
            "## Giới hạn",
            "",
            *[f"- {item}" for item in report["limitations"]],
            "",
        ]
    )
    (directory / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return directory
