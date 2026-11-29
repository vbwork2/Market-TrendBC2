"""Offline replay plus opt-in real AI/embedding experiments; never publish or send email."""

import json
import math
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from sqlalchemy import Engine

from bc02.adapters.clients import EmbeddingClient
from bc02.adapters.scoring import RubricLabeler, RubricScore
from bc02.config import Configuration, DomainPack
from bc02.pipeline.cluster_labels import ClusterArticle, similarities
from bc02.pipeline.eda import DISCLAIMER, load_snapshot, write_csv
from bc02.pipeline.evaluation import EvaluationItem, load_items, signature
from bc02.pipeline.evaluation_metrics import classification, clustering
from bc02.pipeline.filtering import screen_document
from bc02.pipeline.processing import cosine
from bc02.pipeline.topics import contains_term
from bc02.policy.gate import PolicyDenied, check_url

EXPERIMENT_VERSION = "filter-merge-v1"
BASELINE_MERGE = 0.88
CROSS_LANGUAGE_THRESHOLDS = (0.65, 0.70, 0.75, 0.80, 0.85)


class Components:
    def __init__(self, parents: list[int]) -> None:
        self.parents = parents

    def root(self, item: int) -> int:
        while item != self.parents[item]:
            self.parents[item] = self.parents[self.parents[item]]
            item = self.parents[item]
        return item

    def join(self, first: int, second: int) -> None:
        self.parents[self.root(second)] = self.root(first)


def evaluate_cross_language(
    articles: list[ClusterArticle], labels: dict[tuple[str, str], bool]
) -> dict[str, Any]:
    """Sweep a two-stage merge on the corpus, then score only human-labeled pairs."""
    positions = {article.id: index for index, article in enumerate(articles)}
    mono = Components(list(range(len(articles))))
    cross_edges = []
    for a, b, similarity in similarities(articles, min(CROSS_LANGUAGE_THRESHOLDS)):
        first, second = articles[a], articles[b]
        if first.language == second.language:
            if similarity >= BASELINE_MERGE:
                mono.join(a, b)
        elif (
            first.published is not None
            and second.published is not None
            and abs((first.published - second.published).days) <= 14
            and first.anchors & second.anchors
        ):
            cross_edges.append((a, b, similarity))

    reference = [
        (
            positions[a],
            positions[b],
            same,
            articles[positions[a]].language != articles[positions[b]].language,
        )
        for (a, b), same in labels.items()
    ]
    scores = {(a, b): cosine(articles[a].vector, articles[b].vector) for a, b, _, _ in reference}
    if any(not 0.65 - 1e-9 <= score <= 0.90 + 1e-9 for score in scores.values()):
        raise ValueError("A labeled pair no longer belongs to the exported cosine interval")

    def metrics(groups: Components | None) -> dict[str, Any]:
        overall, cross_language = [], []
        for a, b, same, cross in reference:
            score = scores[a, b] if groups is None else None
            predicted = (
                score >= BASELINE_MERGE
                if score is not None
                else (groups is not None and groups.root(a) == groups.root(b))
            )
            outcome = (same, predicted, score)
            overall.append(outcome)
            if cross:
                cross_language.append(outcome)
        return {
            "overall": classification(overall),
            "cross_language": classification(cross_language),
        }

    baseline = metrics(None)
    variants = []
    for threshold in CROSS_LANGUAGE_THRESHOLDS:
        groups = Components(mono.parents.copy())
        for a, b, similarity in cross_edges:
            if similarity >= threshold:
                groups.join(a, b)
        result = metrics(groups)
        overall_precision = result["overall"]["precision"]
        baseline_precision = baseline["overall"]["precision"]
        overall_recall = result["overall"]["recall"]
        baseline_recall = baseline["overall"]["recall"]
        cross_recall = result["cross_language"]["recall"]
        variants.append(
            {
                "threshold": threshold,
                **result,
                "false_merge_gate": (
                    overall_precision is not None
                    and baseline_precision is not None
                    and overall_precision >= max(0.95, baseline_precision)
                ),
                "recall_gate": (
                    cross_recall is not None
                    and cross_recall >= 0.60
                    and overall_recall is not None
                    and baseline_recall is not None
                    and overall_recall - baseline_recall >= 0.15 - 1e-9
                ),
                "top_10_review": "pending",
            }
        )
    return {
        "method": "cross-language-merge-v1",
        "articles": len(articles),
        "baseline": {"threshold": BASELINE_MERGE, **baseline},
        "variants": variants,
        "runtime_change_eligible": False,
    }


def event_text(title: str, body: str, config: Configuration) -> str:
    terms = [
        term for pack in config.domains for words in pack.filter_terms.values() for term in words
    ]
    signals = [term for words in config.pipeline.market_signals.values() for term in words]
    paragraphs = [line.strip() for line in body.splitlines() if line.strip()]
    selected = [
        line
        for line in paragraphs
        if any(contains_term(line, term) for term in terms)
        and any(contains_term(line, term) for term in signals)
    ]
    # Fall back to the first paragraph, never combine unrelated paragraphs into an event.
    return (title + "\n" + "\n".join(selected or paragraphs[:1]))[
        : config.pipeline.evaluation.event_context_chars
    ]


def validate_vector(vector: list[float], config: Configuration) -> None:
    if (
        len(vector) != config.pipeline.embedding["dimensions"]
        or not all(math.isfinite(value) for value in vector)
        or not any(vector)
    ):
        raise ValueError("Embedding must be a finite nonzero 1024-dimensional vector")


def embedding_vector(
    body: str,
    embedding: EmbeddingClient,
    config: Configuration,
    cache: Path,
) -> list[float]:
    text = body[: int(config.pipeline.embedding["max_chars"])]
    key = signature(
        {
            "text": text,
            "model": getattr(embedding, "model", type(embedding).__name__),
            "version": EXPERIMENT_VERSION,
        }
    )
    path = cache / f"{key}.vector.json"
    if path.exists():
        vector = [float(value) for value in json.loads(path.read_text(encoding="utf-8"))]
    else:
        vector = embedding.embed(text)
        validate_vector(vector, config)
        path.write_text(json.dumps(vector), encoding="utf-8")
    validate_vector(vector, config)
    return vector


def scope_description(pack: DomainPack, config: Configuration) -> str:
    # Runtime rubric supplies the scope definition; expected labels never enter retrieval.
    return pack.name + "\n" + config.rubrics[pack.domain_id].text


def group_vectors(
    items: list[EvaluationItem],
    vectors: dict[str, list[float]],
    config: Configuration,
) -> dict[str, str]:
    groups: dict[str, str] = {}
    prior: list[EvaluationItem] = []
    settings = config.pipeline.story_merge
    for item in sorted(items, key=lambda row: (row.collected_at, row.document_id)):
        if item.document_id not in vectors:
            continue
        group = item.document_id
        for other in prior:
            if abs((item.collected_at - other.collected_at).days) > settings["window_days"]:
                continue
            if (
                cosine(vectors[item.document_id], vectors[other.document_id])
                >= settings["cosine_threshold"]
            ):
                group = groups[other.document_id]
                break
        groups[item.document_id] = group
        prior.append(item)
    return groups


def score_item(
    labeler: RubricLabeler,
    text: str,
    item: EvaluationItem,
    pack: DomainPack,
    config: Configuration,
    cache: Path,
) -> tuple[dict[str, Any], bool]:
    key = signature(
        {
            "document": item.content_hash,
            "url": item.url,
            "scope": pack.domain_id,
            "rubric": config.rubrics[pack.domain_id].text,
            "model": labeler.client.model,
            "settings": {
                "max_input_chars": labeler.client.settings.max_input_chars,
                "max_output_tokens": labeler.client.settings.max_output_tokens,
            },
            "prompt_version": config.pipeline.evaluation.prompt_version,
            "evidence_limit": config.pipeline.eda.context_chars,
            "version": EXPERIMENT_VERSION,
        }
    )
    path = cache / f"{key}.score.json"
    if path.exists():
        saved: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        score = RubricScore.model_validate(saved["output"])
        if score.evidence not in text or score.dimension not in pack.dimensions:
            raise ValueError("Cached evidence or dimension is invalid")
        return saved, True
    before = labeler.client.cost
    score = labeler.label(text, pack, item.url)
    saved = {
        "origin": "ai",
        "document_id": item.document_id,
        "content_hash": item.content_hash,
        "scope": pack.domain_id,
        "url": item.url,
        "output": score.model_dump(),
        "requested_model": labeler.client.model,
        "model": str(labeler.client.audit[-1].get("model", labeler.client.model)),
        "prompt_version": config.pipeline.evaluation.prompt_version,
        "evidence_limit": config.pipeline.eda.context_chars,
        "rubric_hash": signature(config.rubrics[pack.domain_id].text),
        "cost_usd": labeler.client.cost - before,
    }
    path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    return saved, False


def run_experiments(
    engine: Engine,
    config: Configuration,
    dataset: Path,
    labeler: RubricLabeler | None = None,
    embedding: EmbeddingClient | None = None,
    split: str = "diagnostic",
) -> Path:
    items = load_items(dataset, config)
    selected_splits = {"legacy", "unassigned"} if split == "diagnostic" else {split}
    selected = [item for item in items if item.split in selected_splits]
    if not selected:
        raise ValueError("No documents in requested split")
    snapshot = load_snapshot(engine)
    raws = {raw["id"]: raw for raw in snapshot["documents"]}
    settings = config.pipeline.evaluation
    cache = settings.output_dir / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    reports: list[dict[str, Any]] = []
    vectors: dict[str, dict[str, list[float]]] = {"whole_article": {}, "title_event": {}}
    anchors: dict[str, list[float]] = {}
    embedding_error = None
    if embedding is not None:
        try:
            for pack in config.domains:
                if pack.status == "active":
                    anchors[pack.domain_id] = embedding_vector(
                        scope_description(pack, config),
                        embedding,
                        config,
                        cache,
                    )
        except (ValueError, httpx.HTTPError, OSError):
            embedding_error = (
                "Embedding unavailable; semantic stages were not replaced by fake vectors"
            )
    for item in selected:
        raw = raws.get(item.document_id)
        if (
            raw is None
            or raw["content_hash"] != item.content_hash
            or raw["canonical_url"] != item.url
            or raw["source_id"] != item.source_id
        ):
            reports.append({"document_id": item.document_id, "state": "snapshot_mismatch"})
            continue
        body, details = raw["text"], raw["details"] or {}
        source = snapshot["sources"].get(item.source_id, {})
        assessment = screen_document(
            item.title,
            body,
            item.published_at,
            config,
            (source.get("config") or {}).get("group"),
            stream=source.get("stream"),
        )
        blocked = bool(set(assessment.reasons) & {"too_old", "too_short", "invalid_date"})
        try:
            check_url(item.url)
        except (PolicyDenied, ValueError):
            blocked = True
        if embedding is not None and not embedding_error and not blocked:
            try:
                for mode, text in (
                    ("whole_article", body),
                    ("title_event", event_text(item.title, body, config)),
                ):
                    vectors[mode][item.document_id] = embedding_vector(
                        text, embedding, config, cache
                    )
            except (ValueError, httpx.HTTPError, OSError):
                # One bad document remains visible in completion/error denominators.
                for mode in vectors:
                    vectors[mode].pop(item.document_id, None)
        for pack in config.domains:
            if pack.status != "active":
                continue
            f0 = pack.domain_id in assessment.eligible_scopes and not blocked
            applicable = not source.get("config", {}).get("group") or (
                source["config"]["group"] in pack.source_groups
            )
            vector = vectors["whole_article"].get(item.document_id)
            similarity = cosine(vector, anchors[pack.domain_id]) if vector is not None else None
            f1 = (
                (f0 or similarity >= settings.semantic_min_similarity)
                and not blocked
                and applicable
                if similarity is not None
                else None
            )
            row: dict[str, Any] = {
                "document_id": item.document_id,
                "scope": pack.domain_id,
                "split": item.split,
                "cohort": item.cohort,
                "url": item.url,
                "state": "baseline_only",
                "f0": f0,
                "f1": f1,
                "f2": None,
                "semantic_score": similarity,
                "rule_reasons": assessment.reasons,
                "date_source": details.get("date_source", "missing"),
                "ai_label": None,
            }
            if labeler is not None and not blocked and applicable:
                try:
                    result, reused = score_item(labeler, body, item, pack, config, cache)
                    row.update(ai_label=result, state="ai_cached" if reused else "ai_scored")
                    row["f2"] = (
                        f1 and result["output"]["relevance"] >= settings.useful_relevance
                        if f1 is not None
                        else None
                    )
                except (ValueError, httpx.HTTPError, OSError):
                    row["state"] = "ai_error_or_budget"
            elif blocked:
                row["state"] = "blocked_input"
            # Human references are read after prediction and are never passed to a model.
            reference = item.expected_output.get(pack.domain_id)
            row["reference_present"] = reference is not None
            row["reference_valid"] = reference is not None and reference.evidence in body
            row["human_relevance"] = (
                reference.relevance if reference and row["reference_valid"] else None
            )
            reports.append(row)
    metric_groups: dict[str, list[tuple[bool, bool, float | None]]] = defaultdict(list)
    coverage: dict[str, Counter[str]] = defaultdict(Counter)
    for row in reports:
        if not row.get("reference_valid"):
            continue
        for mode in ("f0", "f1", "f2"):
            coverage_key = f"{row['scope']}:{row['split']}:{mode}"
            coverage[coverage_key]["reference_n"] += 1
            coverage[coverage_key]["prediction_n"] += int(row[mode] is not None)
            coverage[coverage_key]["missing_prediction_n"] += int(row[mode] is None)
            if row[mode] is not None:
                score = (
                    float(row["ai_label"]["output"]["relevance"])
                    if mode == "f2"
                    else (row["semantic_score"] if mode == "f1" else float(row["f0"]))
                )
                metric_groups[f"{row['scope']}:{row['split']}:{mode}"].append(
                    (
                        row["human_relevance"] >= settings.useful_relevance,
                        bool(row[mode]),
                        score,
                    )
                )
    clusters = {mode: group_vectors(selected, values, config) for mode, values in vectors.items()}
    # Exact-hash groups alone cannot validate semantic event merging.
    event_truth = {
        item.document_id: item.event_id for item in selected if item.event_origin == "human"
    }
    summary: dict[str, Any] = {
        "version": EXPERIMENT_VERSION,
        "dataset_hash": signature([item.model_dump(mode="json") for item in items]),
        "config_hash": signature(config.model_dump(mode="json")),
        "split": split,
        "selected_documents": len(selected),
        "total_dataset_documents": len(items),
        "states": dict(Counter(row["state"] for row in reports)),
        "human_reference_rows": sum(bool(row.get("reference_valid")) for row in reports),
        "invalid_reference_rows": sum(
            bool(row.get("reference_present")) and not row.get("reference_valid") for row in reports
        ),
        "metrics": {key: classification(values) for key, values in metric_groups.items()},
        "metric_coverage": {key: dict(value) for key, value in coverage.items()},
        "merge_metrics": {
            mode: clustering(event_truth, predicted) for mode, predicted in clusters.items()
        },
        "clusters": clusters,
        "embedding_error": embedding_error,
        "llm_calls": labeler.client.calls if labeler else 0,
        "llm_cost_usd": labeler.client.cost if labeler else 0,
        "label_cost_usd_total": sum(
            row["ai_label"]["cost_usd"] for row in reports if row.get("ai_label")
        ),
        "ai_label_rows": sum(bool(row.get("ai_label")) for row in reports),
        "stages": {
            "F0": "completed",
            "F1": "not_requested"
            if embedding is None
            else "unavailable"
            if embedding_error
            else "executed",
            "F2": "requires_ai_and_embedding"
            if labeler is None or embedding is None
            else "unavailable"
            if embedding_error
            else "executed",
        },
        "llm_audit": labeler.client.audit if labeler else [],
        "embedding_model": getattr(embedding, "model", None),
        "disclaimer": DISCLAIMER,
        "limitations": [
            "AI labels are predictions, never human ground truth; "
            "metrics require human references.",
            "Metrics are unweighted for the selected sample, "
            "not estimates for the entire web/corpus.",
            "Diagnostic legacy data is not C0; held-out test requires an explicit split selection.",
            "Embedding/schema/evidence checks do not prove correctness "
            "of relevance or event identity.",
            "Merge variants are experiments; runtime thresholds and publication remain unchanged.",
        ],
    }
    directory = settings.output_dir / "runs" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    try:
        directory.mkdir(parents=True)
    except FileExistsError:
        directory = directory.with_name(f"{directory.name}-{uuid4().hex}")
        directory.mkdir()
    (directory / "results.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in reports), encoding="utf-8"
    )
    (directory / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_csv(
        directory / "ai_labels.csv",
        [
            "document_id",
            "scope",
            "url",
            "relevance",
            "dimension",
            "reason",
            "evidence",
            "model",
            "prompt_version",
            "origin",
            "cost_usd",
        ],
        (
            {
                "document_id": row["document_id"],
                "scope": row["scope"],
                "url": row["url"],
                **row["ai_label"]["output"],
                **{
                    key: row["ai_label"][key]
                    for key in ("model", "prompt_version", "origin", "cost_usd")
                },
            }
            for row in reports
            if row.get("ai_label")
        ),
    )
    (directory / "report.md").write_text(
        "# A1/A3 replay\n\n" + DISCLAIMER + "\n\n"
        f"Documents: {len(selected)}. States: {summary['states']}.\n\n"
        f"Human reference rows: {summary['human_reference_rows']}. "
        "Metrics without references remain unavailable. See summary.json and results.jsonl.\n\n"
        + "\n".join(f"- {item}" for item in summary["limitations"]),
        encoding="utf-8",
    )
    return directory
