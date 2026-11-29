"""Requests to follow, review or list things, answered by code from published data.

A request never writes anything. It returns the proposed actions, and apply() runs only when
the reader presses the matching button (AGENTS.md: saving happens on a user click). apply()
reads the store back before it reports success. No model call is made here.
"""

import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Literal, get_args

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from bc02.assistant import monitoring
from bc02.assistant import profile as interests
from bc02.assistant.watch import pending, watch
from bc02.chat import render
from bc02.chat.assistant import Item, Reply, source_entry
from bc02.chat.context import ChatContext
from bc02.chat.guard import mask_pii, refusal_kind
from bc02.chat.intents import (
    REMOVE,
    SELF,
    TRACK,
    Intent,
    countries_in,
    detect,
    mentions,
)
from bc02.config import Configuration
from bc02.dashboard.follows import Follows
from bc02.db.locks import LockBusy
from bc02.delivery.mail import recipient_groups
from bc02.pipeline.entities import Entity, EntityKind, approve_entity, load_entities
from bc02.pipeline.insights import MISSING, plain
from bc02.pipeline.topic_profiles import StoryVersion, Topic, catalogue, matching, story_version
from bc02.pipeline.trends import snapshot_key, week_range

Row = dict[str, Any]
Operation = Literal[
    "follow",
    "unfollow",
    "watch_question",
    "register",
    "subscribe_report",
    "unsubscribe_report",
]
Kind = Literal["topic", "entity", "question", "report"]

STATUS = "command"
# Items listed under one tracked topic or entity, and candidates offered when a name is unclear.
UPDATES_PER_ITEM = 3
MAX_CHOICES = 5
EXAMPLE_STORIES = 3
ADMIN_OPERATIONS = {"register", "subscribe_report", "unsubscribe_report"}
ADMIN_REQUIRED = "Dùng tài khoản quản trị để đổi danh mục hoặc cài đặt người nhận báo cáo."

PUSH = re.compile(r"\b(?:email|mail|zalo|sms|tin nhan|thong bao day|nhac (?:toi|minh))\b")
# Accent-free words naming an entity kind of config/entities.yaml.
ENTITY_KINDS = {
    "co quan": ("agency",),
    "cong ty": ("company", "private_group", "brand"),
    "doanh nghiep": ("company", "private_group", "brand"),
    "thuong hieu": ("brand",),
    "chuong trinh": ("program", "subsidy"),
    "chinh sach": ("policy", "law", "subsidy"),
    "co so": ("facility", "public_facility"),
    "benh vien": ("facility",),
}
KIND_LABELS = {
    "agency": "cơ quan",
    "brand": "thương hiệu",
    "company": "công ty",
    "facility": "cơ sở",
    "law": "văn bản pháp luật",
    "policy": "chính sách",
    "private_group": "nhóm tư nhân",
    "program": "chương trình",
    "public_facility": "cơ sở công lập",
    "subsidy": "trợ cấp",
}
REFERENCE = re.compile(r"\b(?:cai|chuyen|tin|muc|cong ty|don vi|chu de|noi dung|bai) (?:nay|do)\b")


@dataclass(frozen=True)
class Action:
    """One change the reader may confirm; nothing happens until apply() is called."""

    operation: Operation
    kind: Kind
    target: str
    label: str
    country: str = ""
    domains: tuple[str, ...] = ()
    # Catalogue kind of config/entities.yaml for a "register" action.
    category: str = ""
    # Reader name or role for a periodic report subscription; never an email address.
    audience: str = ""


@dataclass(frozen=True)
class Target:
    kind: Literal["topic", "entity"]
    target: str
    label: str
    country: str = ""


@dataclass
class Found:
    targets: list[Target] = field(default_factory=list)
    country: str = ""


def reader_follows(engine: Engine, config: Configuration, user: str) -> Follows:
    """The same follow store the dashboard pages read for this reader."""
    database = engine.url.render_as_string(hide_password=False)
    follows = Follows(
        config.pipeline.dashboard.topic_workspace_db, sha256(database.encode()).hexdigest()
    )
    return follows.for_profile(user if config.pipeline.dashboard.personal_assistant else "")


def _entity_targets(question: str, rows: Sequence[Row], config: Configuration) -> list[Target]:
    """Catalogue entities and published fact entities named in full in the request."""
    text = plain(question)
    catalog = load_entities(config)
    named: list[tuple[str, Target]] = []
    for entity in catalog.entities:
        for alias in (entity.name, *entity.aliases):
            if mentions(text, plain(alias)):
                target = Target("entity", entity.name, entity.name, entity.country)
                named.append((plain(alias), target))
    for row in rows:
        for fact in row.get("facts", []):
            name = str(fact["entity"])
            key = plain(name)
            if (
                len(key.split()) < 2
                or catalog.is_excluded(name)
                or catalog.canonical(name, row["country"])
                or not mentions(text, key)
            ):
                continue
            named.append((key, Target("entity", name, name, str(row["country"]))))
    # A name inside a longer matched name is part of that name, not a second entity.
    longest = [
        target
        for alias, target in named
        if not any(alias != other and alias in other for other, _ in named)
    ]
    unique: dict[tuple[str, str], Target] = {}
    for target in longest:
        unique.setdefault((plain(target.target), target.country), target)
    return list(unique.values())


def _partial_entities(question: str, config: Configuration) -> list[Target]:
    """Catalogue names that begin with the phrase the reader used, such as a shared group name."""
    text = plain(question).strip(" .!?")
    for pattern in (*TRACK, *REMOVE):
        text = re.sub(pattern, " ", text)
    text = re.sub(r"\b(?:ban|nhe|nua|giup toi|giup minh|ve)\b", " ", text)
    phrase = " ".join(text.split())
    if len(phrase.split()) < 3:
        return []
    return [
        Target("entity", entity.name, entity.name, entity.country)
        for entity in load_entities(config).entities
        if plain(entity.name).startswith(phrase + " ")
    ]


def _names_nothing(question: str) -> bool:
    """True when the request carries only its command words, such as "theo dõi giúp mình"."""
    text = plain(question).strip(" .!?")
    for pattern in (*TRACK, *REMOVE):
        text = re.sub(pattern, " ", text)
    text = re.sub(rf"\b(?:ban|nhe|nha|nua|voi|giup|ho|dum|theo doi|{SELF})\b", " ", text)
    return not text.split()


def _topic_phrases(topic: Topic) -> list[str]:
    names = [topic.name, *topic.aliases]
    return [
        phrase
        for name in names
        for phrase in (part.strip().casefold() for part in re.split(r"[,()]| và ", name))
        if phrase
    ]


def _scopes_in(question: str, config: Configuration) -> set[str]:
    text = question.casefold()
    terms = config.pipeline.chatbot.companion.scope_terms
    return {
        pack.domain_id
        for pack in config.domains
        if pack.status == "active"
        and any(
            mentions(text, term.casefold()) for term in (pack.name, *terms.get(pack.domain_id, []))
        )
    }


def _topic_targets(question: str, config: Configuration) -> list[Target]:
    """Best-matching topics; a request that names only a scope offers that scope's topics."""
    text = question.casefold()
    scopes = _scopes_in(question, config)
    topics = catalogue(config)
    scores = {
        key: sum(len(phrase) for phrase in set(_topic_phrases(topic)) if mentions(text, phrase))
        for key, topic in topics.items()
        if not scopes or topic.scope in scopes
    }
    best = max(scores.values(), default=0)
    if best:
        keys = [key for key, score in scores.items() if score == best]
    elif len(scopes) == 1:
        keys = list(scores)
    else:
        keys = []
    return [Target("topic", key, f"{topics[key].name} · {topics[key].scope_name}") for key in keys]


def _focus_targets(
    context: ChatContext,
    focus: Sequence[StoryVersion],
    rows: Sequence[Row],
    config: Configuration,
) -> list[Target]:
    """What "cái này" refers to: the open topic, else the entities of the cited stories."""
    topics = catalogue(config)
    if context.topic_id in topics:
        topic = topics[context.topic_id]
        return [Target("topic", topic.id, f"{topic.name} · {topic.scope_name}")]
    versions = {context.entity} if context.entity else set(focus)
    cited = [row for row in rows if story_version(row) in versions]
    catalog = load_entities(config)
    targets: list[Target] = []
    for row in cited:
        for fact in row.get("facts", []):
            name = str(fact["entity"])
            if catalog.is_excluded(name):
                continue
            entity = catalog.canonical(name, row["country"])
            shown = entity.name if entity else name
            targets.append(Target("entity", shown, shown, str(row["country"])))
    if not targets:
        targets = [
            Target("topic", key, f"{topic.name} · {topic.scope_name}")
            for key, topic in topics.items()
            if any(matching(topic, row) for row in cited)
        ]
    return list(dict.fromkeys(targets))


def resolve(
    question: str,
    rows: Sequence[Row],
    config: Configuration,
    context: ChatContext,
    focus: Sequence[StoryVersion] = (),
) -> Found:
    """Every plausible target of a request; more than one means the reader must choose."""
    countries = countries_in(question, rows, config)
    country = countries[0] if len(countries) == 1 else ""
    targets = _entity_targets(question, rows, config)
    if country:
        targets = [t for t in targets if not t.country or t.country == country] or targets
    catalog = load_entities(config)
    if not any(catalog.canonical(t.target, t.country) for t in targets):
        # A generic published name shared by several approved entities offers those entities.
        partial = _partial_entities(question, config)
        if country:
            partial = [t for t in partial if t.country == country] or partial
        if len(partial) > 1 or not targets:
            targets = partial
    if not targets:
        targets = _topic_targets(question, config)
    # An unknown name must not silently become whatever is open on screen.
    if not targets and (REFERENCE.search(plain(question)) or _names_nothing(question)):
        targets = _focus_targets(context, focus, rows, config)
    return Found(targets, country)


def _current(rows: Sequence[Row]) -> list[Row]:
    return [row for row in rows if row["current"]]


def _matches(row: Row, target: Target, config: Configuration) -> bool:
    if target.kind == "topic":
        topic = catalogue(config).get(target.target)
        return topic is not None and matching(topic, row)
    wanted = interests.Profile(
        watched_entities=[interests.WatchedEntity(name=target.target, country=target.country)]
    )
    return bool(interests.watched_names(row, wanted, load_entities(config)))


class Sources:
    """Number cited published stories once each, in order of first mention."""

    def __init__(self, rows: list[Row], config: Configuration) -> None:
        self.rows = rows
        self.config = config
        self.entries: dict[StoryVersion, dict[str, Any]] = {}

    def cite(self, row: Row) -> str:
        version = story_version(row)
        if version not in self.entries:
            number = len(self.entries) + 1
            item = Item(f"s{number}", "story", "", row=row)
            self.entries[version] = source_entry(number, item, self.rows, self.config)
        return f"[{self.entries[version]['n']}]"

    def line(self, row: Row) -> str:
        flag = " · Cần kiểm tra" if row["flags"] else ""
        return (
            f"- {row['title']} ({row['country']}, tuần {week_range(row['week'])}){flag} "
            f"{self.cite(row)}"
        )

    def reply(
        self,
        text: str,
        intent: Intent,
        actions: Sequence[Action] = (),
        choices: Sequence[str] = (),
        context: ChatContext | None = None,
    ) -> Reply:
        return Reply(
            text,
            intent,
            list(self.entries.values()),
            status=STATUS,
            context=context or ChatContext(),
            actions=tuple(actions),
            choices=tuple(choices),
        )


def _followed(
    engine: Engine, config: Configuration, user: str
) -> tuple[list[Target], interests.Profile | None]:
    topics = catalogue(config)
    followed, _ = reader_follows(engine, config, user).read()
    targets = [
        Target("topic", key, f"{topics[key].name} · {topics[key].scope_name}")
        for key in sorted(followed)
        if key in topics
    ]
    profile = interests.load(engine, user) if config.pipeline.dashboard.personal_assistant else None
    if profile:
        targets += [
            Target(
                "entity",
                item.name,
                item.name + (f" · {item.country}" if item.country else ""),
                item.country,
            )
            for item in profile.watched_entities
        ]
    return targets, profile


def _same_entity(left: Target, item: interests.WatchedEntity, config: Configuration) -> bool:
    catalog = load_entities(config)
    country = left.country

    def identity(name: str, place: str) -> str:
        entity = catalog.canonical(name, place)
        return entity.id if entity else plain(name)

    return plain(item.country) in {"", plain(country)} and identity(item.name, country) == identity(
        left.target, country
    )


def _is_followed(engine: Engine, config: Configuration, user: str, target: Target) -> bool:
    targets, profile = _followed(engine, config, user)
    if target.kind == "topic":
        return any(item.kind == "topic" and item.target == target.target for item in targets)
    return profile is not None and any(
        _same_entity(target, item, config) for item in profile.watched_entities
    )


def _choose(found: Found, intent: Intent, sources: Sources) -> Reply:
    verb = "bỏ theo dõi" if intent == "track_remove" else "theo dõi"
    if not found.targets:
        return sources.reply(
            f"Tôi chưa xác định được bạn muốn {verb} mục nào. Hãy nêu tên chủ đề, đơn vị "
            "hoặc chương trình, ví dụ “Theo dõi giúp tôi chính sách IVF ở Hàn Quốc”.",
            intent,
        )
    shown = found.targets[:MAX_CHOICES]
    lines = [
        f"- {target.label}" + (f" ({target.country})" if target.country else "") for target in shown
    ]
    hidden = len(found.targets) - len(shown)
    command = "Bỏ theo dõi" if intent == "track_remove" else "Theo dõi giúp tôi"
    return sources.reply(
        f"Có {len(found.targets)} mục khớp yêu cầu, bạn muốn {verb} mục nào?\n\n"
        + "\n".join(lines)
        + (f"\n\nCòn {hidden} mục khác; hãy nêu tên cụ thể hơn." if hidden else ""),
        intent,
        choices=[
            f"{command} " + (f"chủ đề {target.label}" if target.kind == "topic" else target.target)
            for target in shown
        ],
    )


def _topic_context(target: Target, country: str) -> ChatContext:
    return ChatContext(
        topic_id=target.target,
        domains=(target.target.split("/", 1)[0],),
        countries=(country,) if country else (),
    )


def _target_name(target: Target) -> str:
    return f"chủ đề “{target.label}”" if target.kind == "topic" else f"thực thể “{target.label}”"


def follow_actions(
    engine: Engine, config: Configuration, user: str, target: Target
) -> tuple[list[Action], str]:
    """The follow button for one resolved target, or a note saying why none is offered."""
    profile = interests.load(engine, user) if config.pipeline.dashboard.personal_assistant else None
    if target.kind == "entity" and profile is None:
        return [], (
            "Theo dõi thực thể cần hồ sơ quan tâm. Kiểm tra trang Hồ sơ rồi gửi lại yêu cầu."
        )
    if _is_followed(engine, config, user, target):
        name = _target_name(target)
        return (
            [],
            f"{name[0].upper()}{name[1:]} đã có trong danh sách theo dõi, không cần thêm lần nữa.",
        )
    return [Action("follow", target.kind, target.target, target.label, target.country)], ""


def _published_mentions(name: str, rows: Sequence[Row]) -> dict[str, set[str]]:
    """Countries of the published stories whose title or summary names this exact phrase."""
    key = plain(name)
    found: dict[str, set[str]] = {}
    for row in rows:
        country = str(row.get("country", ""))
        if (
            country
            and country != MISSING
            and mentions(plain(f"{row.get('title', '')} {row.get('summary', '')}"), key)
        ):
            found.setdefault(country, set()).add(str(row["story_id"]))
    return found


def _register(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    name: str,
    category: str,
    rows: Sequence[Row],
) -> tuple[list[Action], str, str] | None:
    """Offer to add a name the reader typed and published stories name; None when not grounded.

    The name must appear in the reader's question and in a published title or summary of one
    country; that country is used, never one the model chose. Nothing is saved here.
    """
    name = " ".join(name.split())
    key = plain(name)
    if (
        user == "demo"
        or not config.pipeline.chatbot.companion.register_entities
        or category not in get_args(EntityKind)
        or len(key) < 3
        or mask_pii(name) != name
        or load_entities(config).is_excluded(name)
        or not mentions(plain(question), key)
    ):
        return None
    places = _published_mentions(name, rows)
    if len(places) != 1:
        return None
    ((country, stories),) = places.items()
    label = KIND_LABELS.get(category, category)
    actions = [Action("register", "entity", name, name, country, category=category)]
    follow, note = follow_actions(engine, config, user, Target("entity", name, name, country))
    actions += follow
    text = (
        f"“{name}” chưa có trong danh mục thực thể. Có {len(stories)} tin đã xuất bản nhắc "
        f"tên này tại {country}. Bấm “Thêm vào danh mục” để thêm như một {label} tại {country}; "
        "danh mục dùng chung cho mọi người và sheet Thực thể trong Excel."
    )
    return actions, text + (f" {note}" if note else ""), "register_proposed"


def propose_follow(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    name: str,
    kind: str,
    country: str,
    rows: Sequence[Row],
    category: str = "",
) -> tuple[list[Action], str, str]:
    """Resolve a name the chat agent passed, using the same catalogue rules as a typed request.

    Returns the proposed actions, a note for the reader and a short status for the agent. The
    name is model output, so it only picks among approved entities, published fact entities and
    topics of the requested kind; nothing is saved here.
    """
    if not config.pipeline.dashboard.topic_workspace:
        return [], "", "disabled"
    found = resolve(name, rows, config, ChatContext())
    targets = [target for target in found.targets if target.kind == kind]
    if country:
        # Same rule as resolve(): keep entities without a country, and never empty the list.
        targets = [
            t for t in targets if not t.country or plain(t.country) == plain(country)
        ] or targets
    # Repeat the name only when the reader typed it; the model's wording is not verified text.
    shown = f"“{name}”" if mentions(plain(question), plain(name)) else "mục này"
    if (
        not targets
        and kind == "entity"
        and (offer := _register(engine, config, user, question, name, category, rows))
    ):
        return offer
    if not targets:
        return (
            [],
            (
                f"Chưa thể theo dõi {shown}: tên này chưa có trong danh mục thực thể hay chủ đề "
                "đã duyệt, và chưa có tin đã xuất bản có số liệu mang tên này."
            ),
            "unknown",
        )
    if len(targets) > 1:
        labels = ", ".join(f"“{t.label}”" for t in targets[:MAX_CHOICES])
        return (
            [],
            (
                f"Có {len(targets)} mục khớp {shown} ({labels}). Hãy gõ “Theo dõi giúp tôi” kèm "
                "tên cụ thể để chọn."
            ),
            "ambiguous",
        )
    actions, note = follow_actions(engine, config, user, targets[0])
    if actions:
        return actions, "", "proposed"
    return [], note, "not_proposed"


def propose_watch_question(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    watch_text: str,
    country: str = "",
    scope: str = "",
) -> tuple[list[Action], str, str]:
    """Propose saving a watched question to recheck after future publishes; saves nothing."""
    if (
        not config.pipeline.dashboard.topic_workspace
        or not config.pipeline.dashboard.personal_assistant
        or not user.strip()
    ):
        return [], "", "disabled"
    cleaned = mask_pii(" ".join(watch_text.split()))[:240].strip()
    if (
        len(cleaned) < 5
        or refusal_kind(cleaned, config.pipeline.chatbot)
        or detect(cleaned) is not None
    ):
        return (
            [],
            "Nội dung câu hỏi chờ chưa hợp lệ hoặc chưa rõ ràng để theo dõi tự động.",
            "invalid",
        )
    active_scopes = {pack.domain_id for pack in config.domains if pack.status == "active"}
    domains = (scope.strip(),) if scope.strip() in active_scopes else ()
    clean_country = " ".join(country.split())[:100]
    if clean_country and clean_country not in question and clean_country not in cleaned:
        cleaned = f"{cleaned.rstrip('?')} ở {clean_country}?"
    elif not cleaned.endswith("?"):
        cleaned += "?"
    current_pending = pending(engine, user)
    if any(plain(item.question) == plain(cleaned) for item in current_pending):
        return (
            [],
            "Câu hỏi chờ tương tự đã được lưu trước đó, không tạo thêm.",
            "not_proposed",
        )
    settings = config.pipeline.assistant.watch
    if len(current_pending) >= settings.max_per_user:
        return (
            [],
            f"Bạn đã đạt giới hạn {settings.max_per_user} câu hỏi chờ. Hãy bỏ bớt ở mục Tôi, "
            "phần Câu hỏi rồi thử lại.",
            "not_proposed",
        )
    action = Action("watch_question", "question", cleaned, cleaned, clean_country, domains)
    note = (
        f"Có thể lưu câu hỏi chờ “{cleaned}”: hệ thống kiểm tra lại sau mỗi kỳ xuất bản, "
        f"trả kết quả một lần trong ứng dụng (mục Tôi, phần Câu hỏi) rồi dừng, hết hạn sau "
        f"{settings.days} ngày (tối đa {settings.max_per_user} câu mỗi người)."
    )
    if PUSH.search(plain(question)):
        note += (
            " Trợ lý chưa gửi tin nhắn hay thông báo đẩy riêng cho từng câu hỏi; kết quả hiện "
            "trong ứng dụng."
        )
    return [action], note, "proposed"


def propose_report_subscription(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    group: str = "",
    audience: str = "",
    unsubscribe: bool = False,
) -> tuple[list[Action], str, str]:
    """Propose assigning or clearing the profile's periodic report group; never exposes emails."""
    if user == "demo":
        return [], ADMIN_REQUIRED, "disabled"
    if (
        not config.pipeline.dashboard.topic_workspace
        or not config.pipeline.dashboard.personal_assistant
    ):
        return [], "", "disabled"
    profile = interests.load(engine, user)
    if profile is None:
        return (
            [],
            "Chưa mở được hồ sơ tài khoản. Kiểm tra trang Hồ sơ trước khi đăng ký báo cáo.",
            "no_profile",
        )
    try:
        groups = recipient_groups()
    except ValueError:
        return (
            [],
            "Cấu hình REPORT_RECIPIENT_GROUPS hiện chưa hợp lệ; hãy báo quản trị viên kiểm tra.",
            "config_error",
        )
    raw_audience = " ".join(audience.split())[:120]
    saw_email = (
        "[email]" in question
        or "@" in group
        or "@" in raw_audience
        or "[email]" in raw_audience
        or mask_pii(raw_audience) != raw_audience
    )
    clean_audience = (
        ""
        if (
            "@" in raw_audience
            or mask_pii(raw_audience) != raw_audience
            or "[email]" in raw_audience
        )
        else raw_audience
    )
    notes: list[str] = []
    if saw_email:
        notes.append(
            "Hệ thống không lưu địa chỉ email vào hồ sơ hay cơ sở dữ liệu; chỉ chọn mã nhóm "
            "email do quản trị viên cấu hình qua REPORT_RECIPIENT_GROUPS."
        )
    if config.pipeline.delivery.outbox_only:
        notes.append(
            "Lưu ý: trong giai đoạn pilot (delivery.outbox_only), báo cáo tuần chỉ ghi vào thư "
            "mục outbox cục bộ, chưa gửi SMTP ra ngoài."
        )
    if unsubscribe:
        if not profile.report_group:
            return (
                [],
                "Hồ sơ hiện chưa đăng ký nhóm email nhận báo cáo định kỳ nào.",
                "not_proposed",
            )
        action = Action("unsubscribe_report", "report", "", f"Nhóm {profile.report_group}")
        return [action], "", "proposed"
    available = sorted(groups.keys())
    if not available:
        notes.append(
            "Chưa có nhóm email nào được cấu hình trong REPORT_RECIPIENT_GROUPS. Quản trị viên "
            "cần cấu hình nhóm email trước."
        )
        return [], " ".join(notes), "no_groups"
    requested = group.strip()
    exact_key = next((key for key in available if key.casefold() == requested.casefold()), "")
    if not exact_key and not requested and len(available) == 1:
        exact_key = available[0]
    if exact_key:
        if profile.report_group == exact_key and (
            not clean_audience or profile.report_audience == clean_audience
        ):
            return [], f"Hồ sơ đã đăng ký nhóm báo cáo “{exact_key}” rồi.", "not_proposed"
        label = f"Nhóm {exact_key}" + (f" · {clean_audience}" if clean_audience else "")
        action = Action("subscribe_report", "report", exact_key, label, audience=clean_audience)
        return [action], " ".join(notes), "proposed"
    candidates = [
        key for key in available if not (profile.report_group == key and not clean_audience)
    ][:MAX_CHOICES]
    actions = [
        Action(
            "subscribe_report",
            "report",
            key,
            f"Nhóm {key}" + (f" · {clean_audience}" if clean_audience else ""),
            audience=clean_audience,
        )
        for key in candidates
    ]
    if requested:
        notes.insert(0, f"Nhóm email chưa khớp danh sách đang cấu hình ({', '.join(available)}).")
    else:
        notes.insert(0, f"Các nhóm email nhận báo cáo hiện có: {', '.join(available)}.")
    return actions, " ".join(notes), "proposed" if actions else "unknown_group"


def _request(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    target: Target,
    country: str,
    rows: list[Row],
    sources: Sources,
) -> Reply:
    personal = config.pipeline.dashboard.personal_assistant
    topic = target.kind == "topic"
    name = f"chủ đề “{target.label}”" if topic else f"thực thể “{target.label}”"
    matched = [
        row
        for row in _current(rows)
        if _matches(row, target, config) and (not country or row["country"] == country)
    ]
    matched.sort(key=lambda row: str(row["published_date"]), reverse=True)
    blocks = [f"Bạn muốn theo dõi {name}" + (f", tập trung vào {country}." if country else ".")]
    if matched:
        blocks.append(
            f"Kỳ đang hiển thị có {len(matched)} tin đã xuất bản khớp"
            + (f" tại {country}" if country else "")
            + ":\n"
            + "\n".join(sources.line(row) for row in matched[:EXAMPLE_STORIES])
        )
    else:
        blocks.append(
            "Kỳ đang hiển thị chưa có tin đã xuất bản khớp"
            + (f" tại {country}" if country else "")
            + ". Đây là độ phủ của nguồn đã thu, chưa nói lên tình hình thị trường."
        )
    actions, note = follow_actions(engine, config, user, target)
    if note:
        blocks.append(note)
    if topic:
        scope = "Theo dõi chủ đề gồm tin được gắn chủ đề này ở mọi quốc gia" + (
            f"; để chỉ xem {country}, dùng bộ lọc quốc gia." if country else "."
        )
    else:
        scope = (
            "Theo dõi thực thể khớp tin có số liệu đã kiểm chứng mang tên này hoặc nêu tên này "
            "trong tiêu đề, tóm tắt" + (f" tại {target.country}" if target.country else "") + "."
        )
    blocks.append(
        scope + " Thay đổi hiện ở mục Tôi, phần Cập nhật, sau mỗi kỳ qua cổng xuất bản, khi "
        "bạn mở trang."
    )
    if personal and user and (country or PUSH.search(plain(question))):
        settings = config.pipeline.assistant.watch
        watched = f"Có thay đổi gì mới về {target.label}"
        if country and country not in target.label:
            watched += f" ở {country}"
        domains = (target.target.split("/", 1)[0],) if topic else ()
        actions.append(
            Action("watch_question", "question", watched + "?", target.label, country, domains)
        )
        blocks.append(
            "Bạn cũng có thể lưu câu hỏi chờ để giữ đúng bộ lọc"
            + (f" {country}" if country else "")
            + f": hệ thống kiểm tra lại sau mỗi kỳ xuất bản, trả kết quả một lần rồi dừng, "
            f"hết hạn sau {settings.days} ngày, tối đa {settings.max_per_user} câu mỗi người."
        )
    if PUSH.search(plain(question)):
        blocks.append(
            "Trợ lý chưa gửi email, tin nhắn hay thông báo đẩy theo yêu cầu riêng; kết quả "
            "chỉ hiện trong ứng dụng."
        )
    if actions:
        blocks.append("Yêu cầu này chưa lưu gì. Bấm nút bên dưới để xác nhận.")
    # Following an entity leaves the article or topic being read as it is.
    return sources.reply(
        "\n\n".join(blocks),
        "track_request",
        actions,
        context=_topic_context(target, country) if topic else None,
    )


def _remove(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    rows: list[Row],
    context: ChatContext,
    sources: Sources,
) -> Reply:
    followed, _ = _followed(engine, config, user)
    named = resolve(question, rows, config, context).targets
    chosen = [
        item
        for item in followed
        if any(
            item.kind == target.kind
            and (
                item.target == target.target
                if item.kind == "topic"
                else _same_entity(
                    target,
                    interests.WatchedEntity(name=item.target, country=item.country),
                    config,
                )
            )
            for target in named
        )
    ]
    if not followed:
        return sources.reply(
            "Bạn chưa theo dõi chủ đề hay thực thể nào, nên không có gì để bỏ.",
            "track_remove",
        )
    if named and not chosen:
        # A named item that is not followed must not turn into a removal of another one.
        return sources.reply(
            ", ".join(f"“{target.label}”" for target in named[:MAX_CHOICES])
            + " không có trong danh sách theo dõi, nên chưa thay đổi gì.\n\n"
            + "Bạn đang theo dõi:\n"
            + "\n".join(f"- {item.label}" for item in followed),
            "track_remove",
        )
    if len(chosen) != 1:
        return _choose(Found(chosen or followed), "track_remove", sources)
    item = chosen[0]
    return sources.reply(
        f"“{item.label}” đang có trong danh sách theo dõi. Chưa thay đổi gì; bấm nút bên dưới "
        "để xác nhận bỏ theo dõi.",
        "track_remove",
        [Action("unfollow", item.kind, item.target, item.label, item.country)],
    )


def _status(engine: Engine, config: Configuration, user: str, sources: Sources) -> Reply:
    followed, _ = _followed(engine, config, user)
    blocks = []
    for kind, title in (("topic", "Chủ đề"), ("entity", "Thực thể")):
        names = [f"- {item.label}" for item in followed if item.kind == kind]
        if names:
            blocks.append(f"**{title} đang theo dõi**\n" + "\n".join(names))
    if config.pipeline.dashboard.personal_assistant:
        questions = [
            f"- {item.question} · "
            + ("đã có câu trả lời" if item.status == "answered" else "đang chờ dữ liệu")
            for item in pending(engine, user)
        ]
        if questions:
            blocks.append("**Câu hỏi chờ**\n" + "\n".join(questions))
    if not blocks:
        blocks.append(
            "Bạn chưa theo dõi mục nào. Thử “Theo dõi giúp tôi chính sách IVF ở Hàn Quốc”."
        )
    return sources.reply("\n\n".join(blocks), "track_status")


def changes_since_previous(rows: Sequence[Row]) -> tuple[list[tuple[Row, str]], int]:
    """Current stories that are new or bring verified updates from a new source, and repeats."""
    events, repeats = monitoring.detect_changes(rows)
    return [(event.row, event.note) for event in events], repeats


def _updates(
    engine: Engine, config: Configuration, user: str, rows: list[Row], sources: Sources
) -> Reply:
    followed, _ = _followed(engine, config, user)
    if not followed:
        return sources.reply(
            "Bạn chưa theo dõi chủ đề hay thực thể nào nên chưa có cập nhật để tổng hợp.",
            "track_updates",
        )
    catalog = load_entities(config)
    events, repeats = monitoring.detect_changes(rows, catalog)
    note_repeats = (
        "Tin cũ không bổ sung diễn biến hoặc số liệu mới từ nguồn khác được xem là đưa lại "
        "và không liệt kê" + (f" ({repeats} tin đưa lại đã được ẩn)." if repeats else ".")
    )
    shown: set[tuple[str, str]] = set()
    blocks: list[str] = []
    quiet: list[str] = []
    for item in followed:
        matched_events = [
            ev
            for ev in events
            if _matches(ev.row, item, config)
            and (str(ev.row["domain_id"]), str(ev.row["story_id"])) not in shown
        ]
        if not matched_events:
            quiet.append(item.label)
            continue
        developments = monitoring.group_developments(matched_events, catalog)
        lines = []
        for dev in developments[:UPDATES_PER_ITEM]:
            for ev in dev.all_events:
                shown.add((str(ev.row["domain_id"]), str(ev.row["story_id"])))
            lines.append(monitoring.format_development(dev, sources.cite))
        hidden = len(developments) - len(lines)
        blocks.append(
            f"**{item.label}** · {len(developments)} diễn biến đáng chú ý\n"
            + "\n".join(lines)
            + (f"\n\nCòn {hidden} diễn biến khác ở mục Tôi, phần Cập nhật." if hidden else "")
        )
    lead = (
        "So với các kỳ đã xuất bản trước, đây là các diễn biến mới và thay đổi đáng chú ý ở "
        "những mục bạn đang theo dõi."
        if blocks
        else "Kỳ đang hiển thị chưa có tin mới hay thay đổi nội dung ở những mục bạn theo dõi."
    )
    if quiet and blocks:
        blocks.append("Chưa có diễn biến mới: " + ", ".join(quiet) + ".")
    return sources.reply("\n\n".join([lead, *blocks, note_repeats]), "track_updates")


def _modify(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    rows: list[Row],
    context: ChatContext,
    sources: Sources,
) -> Reply:
    """Propose confirmable updates to existing tracking (swap targets or narrow by country)."""
    followed, profile = _followed(engine, config, user)
    if not followed:
        return sources.reply(
            "Bạn chưa theo dõi mục nào để điều chỉnh. Hãy nêu chủ đề hoặc thực thể muốn theo "
            "dõi, ví dụ “Theo dõi giúp tôi chính sách IVF ở Hàn Quốc”.",
            "track_modify",
        )
    split = re.split(r"\bsang\b|\bthành\b|\b->\b", question, maxsplit=1, flags=re.IGNORECASE)
    if len(split) == 2:
        left_part, right_part = split
        old_found = resolve(left_part, rows, config, context)
        new_found = resolve(right_part, rows, config, context)
        old_matches = [
            item
            for item in followed
            if any(
                item.kind == target.kind
                and (
                    item.target == target.target
                    if item.kind == "topic"
                    else _same_entity(
                        target,
                        interests.WatchedEntity(name=item.target, country=item.country),
                        config,
                    )
                )
                for target in old_found.targets
            )
        ]
        # Swap between two topics or entities.
        if len(old_matches) == 1 and len(new_found.targets) == 1:
            old_item = old_matches[0]
            new_item = new_found.targets[0]
            actions = [
                Action("unfollow", old_item.kind, old_item.target, old_item.label, old_item.country)
            ]
            blocks = [f"Bạn muốn đổi theo dõi từ “{old_item.label}” sang “{new_item.label}”."]
            if new_item.kind == "entity" and profile is None:
                blocks.append(
                    "Theo dõi thực thể cần hồ sơ quan tâm. Kiểm tra trang Hồ sơ rồi thử lại."
                )
            elif not _is_followed(engine, config, user, new_item):
                actions.append(
                    Action(
                        "follow", new_item.kind, new_item.target, new_item.label, new_item.country
                    )
                )
            else:
                blocks.append(f"“{new_item.label}” đã có trong danh sách theo dõi.")
            blocks.append("Chưa thay đổi gì. Bấm các nút bên dưới để xác nhận từng thao tác.")
            return sources.reply("\n\n".join(blocks), "track_modify", actions)
        # Country narrowing/change via watched question when only countries changed.
        new_countries = countries_in(right_part, rows, config)
        if new_countries:
            country = new_countries[0]
            base = old_matches[0] if len(old_matches) == 1 else followed[0]
            domains = (base.target.split("/", 1)[0],) if base.kind == "topic" else ()
            watched = f"Có thay đổi gì mới về {base.label} ở {country}?"
            actions = (
                [Action("watch_question", "question", watched, base.label, country, domains)]
                if config.pipeline.dashboard.personal_assistant and user
                else []
            )
            blocks = [
                f"Theo dõi chủ đề hiện áp dụng cho mọi quốc gia nên không đổi riêng bộ lọc quốc "
                f"gia trực tiếp trên chủ đề “{base.label}”.",
                f"Để theo dõi riêng diễn biến tại {country}, bạn có thể dùng bộ lọc quốc gia ở "
                f"mục Tôi, phần Cập nhật, hoặc lưu câu hỏi chờ cho phạm vi {country}."
                + (" Yêu cầu này chưa lưu gì; bấm nút bên dưới để xác nhận." if actions else ""),
            ]
            return sources.reply("\n\n".join(blocks), "track_modify", actions)

    return sources.reply(
        "Để điều chỉnh danh sách theo dõi, hãy nêu rõ mục muốn đổi và mục mới "
        "(ví dụ: “Đổi theo dõi từ giá gói ở cữ sang chính sách ở cữ”).\n\n"
        "Hiện bạn đang theo dõi:\n" + "\n".join(f"- {item.label}" for item in followed),
        "track_modify",
    )


def _entity_info(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    rows: list[Row],
    context: ChatContext,
    sources: Sources,
) -> Reply:
    """Rich profile of one or more discovered entities from catalog and published corpus."""
    found = resolve(question, rows, config, context)
    entities = [target for target in found.targets if target.kind == "entity"]
    if not entities:
        return _entity_list(question, config, rows, sources)
    if len(entities) > 1:
        lines = [
            f"- {t.label}" + (f" ({t.country})" if t.country else "")
            for t in entities[:MAX_CHOICES]
        ]
        return sources.reply(
            f"Có {len(entities)} thực thể khớp yêu cầu, bạn muốn xem hồ sơ mục nào?\n\n"
            + "\n".join(lines),
            "entity_info",
            choices=[f"Thông tin về thực thể {t.target}" for t in entities[:MAX_CHOICES]],
        )
    target = entities[0]
    catalog = load_entities(config)
    canonical = catalog.canonical(target.target, target.country)
    matched_rows = sorted(
        (row for row in rows if _matches(row, target, config)),
        key=lambda row: (str(row["published_date"]), str(row["week"])),
        reverse=True,
    )
    # Deduplicate by story_id keeping newest version.
    unique_stories: dict[str, Row] = {}
    for row in matched_rows:
        unique_stories.setdefault(str(row["story_id"]), row)
    stories = list(unique_stories.values())

    if canonical is not None:
        role = KIND_LABELS.get(canonical.kind, canonical.kind)
        header = f"**{canonical.name}** · {role} · {canonical.country}"
        aliases = (
            f"Tên gọi khác trong danh mục: {', '.join(canonical.aliases)}."
            if canonical.aliases
            else ""
        )
    else:
        header = f"**{target.label}**" + (f" · {target.country}" if target.country else "")
        aliases = "Thực thể được ghi nhận từ số liệu đã xuất bản (chưa nằm trong danh mục chuẩn)."

    blocks = [header]
    if aliases:
        blocks.append(aliases)
    if stories:
        recent_lines = []
        for row in stories[:EXAMPLE_STORIES]:
            facts = [
                render.format_fact_phrase(f)
                for f in row.get("facts", ())
                if f.get("value") not in {"", MISSING}
                and (
                    plain(str(f.get("entity", ""))) == plain(target.target)
                    or (
                        canonical is not None
                        and catalog.canonical(str(f.get("entity", "")), row["country"]) == canonical
                    )
                )
            ]
            fact_note = f" — {'; '.join(facts[:2])}" if facts else ""
            recent_lines.append(
                f"- {row['title']} ({row['country']}, tuần {week_range(row['week'])}){fact_note} "
                f"{sources.cite(row)}"
            )
        blocks.append(
            f"Ghi nhận {len(stories)} bản tin đã xuất bản có số liệu liên quan:\n"
            + "\n".join(recent_lines)
        )
    else:
        blocks.append(
            "Hiện chưa có bản tin đã xuất bản kèm số liệu nào gắn trực tiếp với thực thể này."
        )

    actions: list[Action] = []
    personal = config.pipeline.dashboard.personal_assistant
    profile = interests.load(engine, user) if personal else None
    if _is_followed(engine, config, user, target):
        blocks.append("Thực thể này đang nằm trong danh sách theo dõi của bạn.")
    elif profile is not None:
        actions.append(Action("follow", "entity", target.target, target.label, target.country))
        blocks.append(
            "Bạn chưa theo dõi thực thể này. Nếu muốn nhận cập nhật khi có số liệu mới, bấm nút "
            "bên dưới để xác nhận."
        )
    return sources.reply("\n\n".join(blocks), "entity_info", actions)


def _entity_list(question: str, config: Configuration, rows: list[Row], sources: Sources) -> Reply:
    text = plain(question)
    kinds = {kind for word, values in ENTITY_KINDS.items() if word in text for kind in values}
    countries = countries_in(question, rows, config)
    catalog = load_entities(config)
    latest: dict[str, dict[str, Row]] = {}
    for row in sorted(rows, key=snapshot_key):
        for fact in row.get("facts", []):
            if entity := catalog.canonical(str(fact["entity"]), row["country"]):
                latest.setdefault(entity.id, {})[str(row["story_id"])] = row

    def count(entity: Entity) -> int:
        return len(latest.get(entity.id, {}))

    selected = sorted(
        (
            entity
            for entity in catalog.entities
            if (not kinds or entity.kind in kinds)
            and (not countries or entity.country in countries)
        ),
        key=lambda entity: (-count(entity), entity.name),
    )
    place = f" ở {', '.join(countries)}" if countries else ""
    if not selected:
        return sources.reply(
            f"Danh mục thực thể chưa có mục phù hợp{place}. Danh mục do người vận hành duyệt "
            "nên chưa bao quát mọi đơn vị trong tin.",
            "entity_list",
        )
    lines = []
    for entity in selected:
        detail = f"- {entity.name} · {KIND_LABELS.get(entity.kind, entity.kind)}"
        if not countries:
            detail += f" · {entity.country}"
        if stories := list(latest.get(entity.id, {}).values()):
            detail += f" · {len(stories)} tin có số liệu {sources.cite(stories[-1])}"
        else:
            detail += " · chưa có tin đã xuất bản kèm số liệu"
        lines.append(detail)
    return sources.reply(
        f"Danh mục đã duyệt có {len(selected)} thực thể phù hợp{place}:\n\n"
        + "\n".join(lines)
        + "\n\nSố tin chỉ phản ánh dữ liệu đã thu, không đo quy mô hay vị thế của đơn vị.",
        "entity_list",
    )


def handle(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    rows: list[Row],
    context: ChatContext,
    focus: Sequence[StoryVersion] = (),
) -> Reply | None:
    """Answer a tracking or listing request, or None so the question goes to search."""
    intent = detect(question)
    if intent is None:
        return None
    sources = Sources(rows, config)
    if intent == "entity_list":
        return _entity_list(question, config, rows, sources)
    if intent == "entity_info":
        return _entity_info(engine, config, user, question, rows, context, sources)
    if not config.pipeline.dashboard.topic_workspace:
        return sources.reply("Tính năng theo dõi đang tắt trong cấu hình hiện tại.", intent)
    if intent == "track_status":
        return _status(engine, config, user, sources)
    if intent == "track_updates":
        return _updates(engine, config, user, rows, sources)
    if intent == "track_modify":
        return _modify(engine, config, user, question, rows, context, sources)
    if intent == "track_remove":
        return _remove(engine, config, user, question, rows, context, sources)
    found = resolve(question, rows, config, context, focus)
    if not found.targets and question.rstrip().endswith("?"):
        # A question naming nothing that can be followed is more likely a search.
        return None
    if len(found.targets) != 1:
        return _choose(found, intent, sources)
    target = found.targets[0]
    country = found.country or (target.country if target.kind == "entity" else "")
    return _request(engine, config, user, question, target, country, rows, sources)


def apply(engine: Engine, config: Configuration, user: str, action: Action) -> tuple[bool, str]:
    """Save one confirmed action and report only what reading the store back shows."""
    if user == "demo" and action.operation in ADMIN_OPERATIONS:
        return False, ADMIN_REQUIRED
    target = Target(
        "entity" if action.kind == "entity" else "topic",
        action.target,
        action.label,
        action.country,
    )
    try:
        if action.kind == "question":
            context = ChatContext(
                domains=action.domains,
                countries=(action.country,) if action.country else (),
            )
            before = {item.id for item in pending(engine, user)}
            key = watch(
                engine,
                config,
                user,
                action.target,
                Reply("", "track_request", status="insufficient_evidence", context=context),
            )
            if key not in {item.id for item in pending(engine, user)}:
                return False, "Chưa xác nhận được câu hỏi chờ. Hãy thử lại."
            if key in before:
                return True, "Câu hỏi này đã được lưu trước đó, không tạo thêm."
            return True, ("Đã lưu câu hỏi chờ. Xem ở mục Tôi, phần Câu hỏi.")
        if action.operation == "register":
            approve_entity(engine, config, action.target, action.category, action.country)
            if load_entities(config).canonical(action.target, action.country) is None:
                return False, "Chưa xác nhận được thay đổi. Hãy thử lại."
            return True, (f"Đã thêm “{action.label}” ({action.country}) vào danh mục thực thể.")
        if action.operation in {"subscribe_report", "unsubscribe_report"}:
            profile = interests.load(engine, user)
            if profile is None:
                return False, "Chưa mở được hồ sơ tài khoản. Kiểm tra trang Hồ sơ rồi thử lại."
            if "@" in action.audience or mask_pii(action.audience) != action.audience:
                return False, "Nhập tên hoặc vai trò người đọc, không lưu địa chỉ email vào hồ sơ."
            if action.operation == "unsubscribe_report":
                if not profile.report_group:
                    return True, "Hồ sơ hiện chưa đăng ký nhóm nhận báo cáo định kỳ nào."
                interests.update_fields(engine, user, report_group="")
                reloaded = interests.load(engine, user)
                if reloaded is None or reloaded.report_group != "":
                    return False, "Chưa xác nhận được thay đổi. Hãy thử lại."
                return True, "Đã hủy đăng ký nhóm nhận báo cáo định kỳ của hồ sơ."
            groups = recipient_groups()
            if action.target not in groups:
                return (
                    False,
                    "Nhóm email đã chọn hiện không có trong cấu hình REPORT_RECIPIENT_GROUPS.",
                )
            audience = action.audience.strip() or profile.report_audience
            if profile.report_group == action.target and profile.report_audience == audience:
                return True, f"Hồ sơ đã đăng ký nhóm báo cáo “{action.target}”."
            interests.update_fields(
                engine, user, report_group=action.target, report_audience=audience
            )
            reloaded = interests.load(engine, user)
            if (
                reloaded is None
                or reloaded.report_group != action.target
                or reloaded.report_audience != audience
            ):
                return False, "Chưa xác nhận được thay đổi. Hãy thử lại."
            suffix = (
                " (Giai đoạn pilot: báo cáo chỉ ghi vào outbox cục bộ.)"
                if config.pipeline.delivery.outbox_only
                else ""
            )
            return True, f"Đã đăng ký nhận báo cáo định kỳ cho nhóm “{action.target}”.{suffix}"
        wanted = action.operation == "follow"
        if _is_followed(engine, config, user, target) == wanted:
            state = "đã có trong" if wanted else "không còn trong"
            return True, f"“{action.label}” {state} danh sách theo dõi."
        if action.kind == "topic":
            reader_follows(engine, config, user).toggle(action.target, wanted)
        else:
            profile = interests.load(engine, user)
            if profile is None:
                return False, "Chưa mở được hồ sơ quan tâm. Kiểm tra trang Hồ sơ rồi thử lại."
            kept = [
                item
                for item in profile.watched_entities
                if wanted or not _same_entity(target, item, config)
            ]
            if wanted:
                kept.append(interests.WatchedEntity(name=action.target, country=action.country))
            interests.update_fields(
                engine, user, watched_entities=[item.model_dump() for item in kept]
            )
        if _is_followed(engine, config, user, target) != wanted:
            return False, "Chưa xác nhận được thay đổi. Hãy thử lại."
    except ValueError as error:
        return False, str(error)
    except LockBusy:
        return False, "Đang lưu một yêu cầu khác cho tên này. Hãy thử lại sau ít phút."
    except (sqlite3.Error, OSError, SQLAlchemyError):
        return False, "Chưa lưu được do lỗi lưu trữ. Dữ liệu cũ giữ nguyên; hãy thử lại."
    if wanted:
        return True, (
            f"Đã theo dõi “{action.label}”. Thay đổi sẽ hiện ở mục Tôi, phần Cập nhật, khi có "
            "kỳ xuất bản mới."
        )
    return True, f"Đã bỏ theo dõi “{action.label}”."
