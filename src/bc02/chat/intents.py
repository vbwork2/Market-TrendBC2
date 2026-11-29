"""Deterministic reading of tracking, modification, and entity requests without model calls.

Only explicit wording counts. A question that merely contains a phrase such as "theo dõi"
(e.g., health monitoring or asking about apps/services) goes to search as before.
"""

import re
from collections.abc import Sequence
from typing import Any, Literal

from bc02.config import Configuration
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import MISSING, plain

Intent = Literal[
    "track_request",
    "track_modify",
    "track_remove",
    "track_status",
    "track_updates",
    "entity_list",
    "entity_info",
]

SELF = r"(?:toi|minh|em|anh|chi)"
# Questions that ask for information are never read as a request to follow: which thing
# tracks or is tracked, how, or a yes/no question. "được không" stays a polite request, and
# "khi nào" belongs to "tell me when".
ASKS = re.compile(
    r"\b(?:nhu the nao|the nao|o dau|bao nhieu|la gi|dung gi|ra sao)\b"
    r"|(?<!khi )\bnao\b.*\btheo doi\b"
    r"|\btheo doi\b[^,.]*(?:\bgi\b|(?<!khi )\bnao\b)"
    r"|(?<!duoc )\b(?:khong|chua)\W*$"
)
UPDATES = (
    rf"\b(?:muc|chu de|thuc the|thu|noi dung|nhung gi) (?:ma )?{SELF} (?:dang )?theo doi\b"
    r".*\b(?:moi|cap nhat|thay doi|bien dong)\b",
    r"\b(?:moi|cap nhat|thay doi|bien dong)\b.*\b(?:muc|chu de|thuc the|thu|noi dung|nhung gi) "
    rf"(?:ma )?{SELF} (?:dang )?theo doi\b",
    r"\bcap nhat (?:tu )?danh sach theo doi\b",
)
LIST = (
    rf"\b{SELF} (?:dang )?theo doi (?:nhung )?(?:gi|chu de nao|muc nao|ai|thuc the nao)\b",
    r"\b(?:danh sach|trang thai) theo doi\b",
    r"\bdang theo doi nhung gi\b",
)
MODIFY = (
    rf"^(?:(?:hay|ban|nho ban|giup {SELF}) )?(?:doi|chuyen|thay doi|cap nhat) "
    r"(?:pham vi |muc |danh sach )?theo doi\b",
    rf"^(?:{SELF} )?muon (?:doi|chuyen|cap nhat) (?:pham vi |muc )?theo doi\b",
)
REMOVE = (
    rf"^(?:(?:hay|thoi|ban|nho ban|giup {SELF}) )?(?:bo|ngung|dung|huy) theo doi\b",
    r"^(?:thoi )?khong theo doi\b.*\bnua\b",
    r"^(?:hay )?(?:xoa|go)\b.*\bkhoi (?:danh sach )?theo doi\b",
)
# Adding to or deleting from the list names the list, yet asks for a change.
ADD_TO_LIST = r"^(?:hay )?them\b.*\bvao (?:danh sach )?theo doi\b"
TRACK = (
    ADD_TO_LIST,
    rf"\btheo doi (?:giup|ho|cho|dum) {SELF}\b",
    rf"\b(?:giup|ho|dum|nho ban) (?:{SELF} )?theo doi\b",
    rf"^(?:hay )?cho {SELF} theo doi\b",
    rf"\bde y (?:giup|ho|cho|dum) {SELF}\b",
    # "cần theo dõi" often states a health need, so only a wish to follow/receive updates counts.
    rf"^(?:{SELF} )?muon (?:dang ky )?theo doi\b",
    rf"^(?:{SELF} )?muon nhan (?:cap nhat|tin moi|thong tin moi) ve\b",
    r"^(?:hay )?(?:dang ky )?theo doi (?:cai nay|chuyen nay|tin nay|muc nay|chu de|thuc the|"
    r"cong ty|don vi|co quan|chuong trinh)\b",
    rf"\bbao (?:cho )?{SELF}(?: biet)?(?: nhe)? (?:khi|neu) co\b",
    rf"\bco gi moi (?:thi )?bao (?:cho )?{SELF}\b",
    rf"\bkhi (?:nao )?co (?:tin|thong tin|cap nhat|thay doi)\b.*\bbao (?:cho )?{SELF}\b",
    rf"\bgui (?:email|mail|thong bao|tin nhan) cho {SELF}\b.*\b(?:khi|neu)\b",
)
ENTITY_LIST = re.compile(
    r"\b(?:liet ke|danh sach)\b.*\b(?:thuc the|danh muc)\b"
    r"|\bthuc the nao\b"
    r"|\btrong danh muc\b.*\b(?:thuc the|cong ty|co quan|don vi|chuong trinh|chinh sach|"
    r"thuong hieu|co so) nao\b"
)
ENTITY_INFO = re.compile(
    rf"^(?:(?:hay|cho {SELF} biet|xem) )?(?:thong tin|ho so|chi tiet) (?:ve )?"
    r"(?:thuc the|don vi|cong ty|co quan)\b"
    r"|^(?:tim hieu|gioi thieu) ve (?:thuc the|don vi|cong ty|co quan)\b"
)
COUNTRY_SHORT = {"Hàn": "Hàn Quốc", "Nhật": "Nhật Bản"}

REPORT_SUBSCRIBE = (
    r"\b(?:dang ky|dang ki|huy|bo|ngung|dung)\b.*\b"
    r"(?:nhan (?:tin|ban tin|bao cao|cap nhat|thong bao|email|mail)|"
    r"bao cao (?:dinh ky|tuan|hang tuan))\b",
    rf"\b(?:muon|cho {SELF}|giup {SELF}|nho ban|hay)\b.*\b"
    r"nhan (?:tin|ban tin|bao cao|cap nhat|thong tin moi)\b",
    r"\b(?:gui|nhan) (?:bao cao|ban tin) (?:tuan|hang tuan|dinh ky)\b",
    r"\bnhom email\b.*\b(?:bao cao|nhan tin)\b|\b(?:bao cao|nhan tin)\b.*\bnhom email\b",
)
ENTITY_ACTION = (
    r"\b(?:them|dua|bo sung|luu|gan|dang ky|dang ki)\b.*"
    r"\b(?:thuc the(?: theo doi)?|danh muc(?: thuc the)?|danh sach theo doi)\b",
)
GENERAL_ACTION = (
    rf"\b(?:muon|nho ban|giup {SELF}|hay) (?:dang ky |dang ki )?"
    r"(?:theo doi|bo theo doi|ngung theo doi|huy theo doi)\b",
    rf"\b(?:theo doi|bao (?:cho )?{SELF})\b.*"
    r"\b(?:thuc the|chu de|cong ty|benh vien|phong kham|trung tam|thuong hieu|"
    r"chuong trinh|chinh sach)\b",
)


def is_action_request(question: str) -> bool:
    """True when the reader asks to subscribe to news/reports or add/track entities."""
    text = plain(question).strip(" .!?")
    if any(re.search(pattern, text) for pattern in REPORT_SUBSCRIBE):
        return True
    if any(re.search(pattern, text) for pattern in ENTITY_ACTION):
        return True
    return not ASKS.search(text) and any(re.search(pattern, text) for pattern in GENERAL_ACTION)


def detect(question: str) -> Intent | None:
    """Read an explicit request about following or listing; anything unclear goes to search."""
    text = plain(question).strip(" .!?")
    if any(re.search(pattern, text) for pattern in UPDATES):
        return "track_updates"
    if any(re.search(pattern, text) for pattern in MODIFY):
        return "track_modify"
    if any(re.search(pattern, text) for pattern in REMOVE):
        return "track_remove"
    if re.search(ADD_TO_LIST, text):
        return "track_request"
    if any(re.search(pattern, text) for pattern in LIST):
        return "track_status"
    if any(re.search(pattern, text) for pattern in TRACK) and not ASKS.search(text):
        return "track_request"
    if ENTITY_LIST.search(text):
        return "entity_list"
    if ENTITY_INFO.search(text):
        return "entity_info"
    return None


def mentions(text: str, phrase: str) -> bool:
    return bool(phrase) and bool(re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text))


def countries_in(question: str, rows: Sequence[dict[str, Any]], config: Configuration) -> list[str]:
    """Countries named with their accents, so a word such as hạn is not read as Hàn."""
    text = question.casefold()
    known = {
        **{str(row["country"]): str(row["country"]) for row in rows},
        **{entity.country: entity.country for entity in load_entities(config).entities},
        **config.pipeline.country_aliases,
        **COUNTRY_SHORT,
    }
    return sorted(
        {
            canonical
            for alias, canonical in known.items()
            if len(alias) >= 3 and alias != MISSING and mentions(text, alias.casefold())
        }
    )
