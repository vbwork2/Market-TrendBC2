"""Offline PV-03 claim sampling and agreement by source language."""

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from bc02.config import StrictModel, read_yaml
from bc02.pipeline.topic_profiles import Row, StoryVersion, fingerprint, story_version, timeline


class Codebook(StrictModel):
    version: str
    frames: dict[str, str]
    source_roles: dict[str, str]
    # Source group -> role, then per source ID; used by the information-flow read model.
    source_role_defaults: dict[str, str] = {}
    source_role_overrides: dict[str, str] = {}

    def role_of(self, source_id: str, group: str) -> str:
        role = self.source_role_overrides.get(
            source_id, self.source_role_defaults.get(group, "unclear")
        )
        return role if role in self.source_roles else "unclear"


class Annotation(StrictModel):
    claim_id: str
    frame_labels: list[str]
    stance_target_claim_id: str | None = None
    stance: Literal["supports", "disputes", "questions", "reports", "unclear"]
    source_role: str
    evidence_ids: list[str]
    review_status: Literal["pending", "independently_reviewed", "adjudicated"] = "pending"
    method_version: str


@dataclass(frozen=True)
class Sample:
    id: str
    version: StoryVersion
    language: str
    text: str
    url: str


def load_codebook() -> Codebook:
    return Codebook.model_validate(read_yaml(Path("config/discourse.yaml")))


def samples(rows: list[Row]) -> dict[str, Sample]:
    result = {}
    for row in timeline(rows):
        version = story_version(row)
        for index, claim in enumerate(row.get("claims", [])):
            claim_id = f"{version[0]}:{version[2]}:{fingerprint(row)}:{index + 1}"
            result[claim_id] = Sample(
                claim_id,
                version,
                row["language"],
                claim["text"],
                claim["source_url"],
            )
    return result


def load_annotations(
    payload: bytes,
    allowed: dict[str, Sample],
    codebook: Codebook,
) -> dict[str, Annotation]:
    records = json.loads(payload)
    if not isinstance(records, list):
        raise ValueError("Tệp nhãn phải chứa danh sách phiếu.")
    result = {}
    for entry in records:
        label = Annotation.model_validate(entry)
        if (
            label.claim_id not in allowed
            or label.claim_id in result
            or label.method_version != codebook.version
            or not label.frame_labels
            or set(label.frame_labels) - codebook.frames.keys()
            or label.source_role not in codebook.source_roles
            or label.evidence_ids != [label.claim_id]
            or label.stance_target_claim_id == label.claim_id
            or (
                label.stance_target_claim_id is not None
                and label.stance_target_claim_id not in allowed
            )
            or (label.stance != "unclear" and not label.stance_target_claim_id)
        ):
            raise ValueError("Nhãn, chứng cứ hoặc phiên bản nhận định không thuộc tập rà soát.")
        result[label.claim_id] = label
    return result


def agreement(
    first: dict[str, Annotation],
    second: dict[str, Annotation],
    allowed: dict[str, Sample],
) -> list[dict[str, str | int | float]]:
    compared: Counter[str] = Counter()
    agreed: Counter[str] = Counter()
    for key in first.keys() & second.keys():
        left, right = first[key], second[key]
        if left.review_status == "pending" or right.review_status == "pending":
            continue
        language = allowed[key].language
        compared[language] += 1
        agreed[language] += int(
            set(left.frame_labels) == set(right.frame_labels)
            and left.stance == right.stance
            and left.stance_target_claim_id == right.stance_target_claim_id
            and left.source_role == right.source_role
        )
    return [
        {
            "Ngôn ngữ": language,
            "Trùng nhãn": agreed[language],
            "Tổng cặp": count,
            "Tỷ lệ đồng thuận": agreed[language] / count,
        }
        for language, count in sorted(compared.items())
    ]


def frame_precision(
    proposed: dict[str, Annotation],
    reference: dict[str, Annotation],
    allowed: dict[str, Sample],
) -> list[dict[str, str | int | float]]:
    total: Counter[str] = Counter()
    correct: Counter[str] = Counter()
    for key in proposed.keys() & reference.keys():
        if (
            reference[key].review_status != "adjudicated"
            or proposed[key].review_status == "pending"
        ):
            continue
        language = allowed[key].language
        frames = set(proposed[key].frame_labels)
        total[language] += len(frames)
        correct[language] += len(frames & set(reference[key].frame_labels))
    return [
        {
            "Ngôn ngữ": language,
            "Nhãn đúng": correct[language],
            "Nhãn dự đoán": count,
            "Precision khung": correct[language] / count,
        }
        for language, count in sorted(total.items())
    ]
