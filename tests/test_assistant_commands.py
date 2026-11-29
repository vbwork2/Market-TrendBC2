"""Tracking and entity requests: routing, scope, confirmation and honest results, offline."""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from chat_golden_fixture import SNAPSHOT, snapshot_row

from bc02.assistant import profile as interests
from bc02.assistant.watch import pending
from bc02.chat import commands
from bc02.chat.assistant import ask
from bc02.chat.context import ChatContext
from bc02.chat.intents import detect, is_action_request
from bc02.config import load_config
from bc02.pipeline import entities as entity_catalog
from bc02.pipeline.topic_profiles import catalogue, story_version

FIXTURE = Path(__file__).parent / "fixtures" / "assistant_golden" / "v1" / "commands.jsonl"
CASES = [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]
NEGATIVES = [
    json.loads(line)
    for line in FIXTURE.with_name("negatives.jsonl").read_text(encoding="utf-8").splitlines()
]
NOW = datetime(2026, 11, 25, 3, 0, tzinfo=UTC)
USER = "lan"


def rows():
    result = [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]
    latest = {}
    for row in result:
        latest[row["domain_id"]] = max(latest.get(row["domain_id"], ""), row["week"])
    for row in result:
        row["current"] = row["week"] == latest[row["domain_id"]]
        row["flag_reasons"] = []
        row["snapshot_published_at"] = None
    return result


class NoModel:
    cost = 0.0
    chat_model = "none"

    def request(self, *args, **kwargs):
        raise AssertionError("A command must not call a model")


@pytest.fixture
def config(tmp_path):
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    return config


def run(engine, config, question, *, context=None, focus=()):
    return commands.handle(engine, config, USER, question, rows(), context or ChatContext(), focus)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_golden_command_routing(case, engine, config) -> None:
    expected = case["expected"]
    intent = detect(case["question"])
    if expected is None:
        assert intent is None
        return
    assert intent == expected["intent"]
    focus_topic = case.get("focus_topic", "")
    context = ChatContext(topic_id=focus_topic) if focus_topic else ChatContext()
    reply = run(engine, config, case["question"], context=context)
    assert reply is not None and reply.status == "command" and reply.cost == 0
    if expected.get("clarify"):
        assert reply.choices or "chưa xác định được" in reply.text
        assert not reply.actions
    if target := expected.get("target"):
        found = commands.resolve(case["question"], rows(), config, context).targets
        assert [item.target for item in found] == [target]
        assert found[0].kind == expected["kind"]
    if country := expected.get("country"):
        if intent == "entity_list":
            assert country in reply.text
        else:
            assert country in reply.context.countries or country in reply.text
    if expected.get("unsupported") == "email":
        assert "chưa gửi email" in reply.text or reply.choices


def test_choices_are_themselves_readable_requests(engine, config) -> None:
    reply = run(engine, config, "Theo dõi giúp tôi trung tâm ở cữ công lập")
    assert len(reply.choices) >= 2
    for choice in reply.choices:
        assert detect(choice) == "track_request"
        assert len(commands.resolve(choice, rows(), config, ChatContext()).targets) == 1


def test_a_request_saves_nothing_until_it_is_confirmed(engine, config) -> None:
    reply = run(engine, config, "Theo dõi giúp tôi những thay đổi về chính sách IVF ở Hàn Quốc.")
    follows = commands.reader_follows(engine, config, USER)
    assert follows.read()[0] == set()
    assert pending(engine, USER, NOW) == []
    assert "chưa lưu gì" in reply.text
    assert [action.operation for action in reply.actions] == ["follow", "watch_question"]
    assert "ở mọi quốc gia" in reply.text and "Đã theo dõi" not in reply.text


def test_confirmed_topic_follow_is_verified_and_not_duplicated(engine, config) -> None:
    question = "Theo dõi giúp tôi giá gói ở cữ"
    action = run(engine, config, question).actions[0]
    saved, message = commands.apply(engine, config, USER, action)
    assert saved and message.startswith("Đã theo dõi")
    follows = commands.reader_follows(engine, config, USER)
    assert follows.read()[0] == {"o_cu/gia_goi_dich_vu"}
    again = run(engine, config, question)
    assert not again.actions and "đã có trong danh sách theo dõi" in again.text
    saved, message = commands.apply(engine, config, USER, action)
    assert saved and "đã có trong" in message
    assert follows.read()[0] == {"o_cu/gia_goi_dich_vu"}


def test_storage_failure_is_reported_as_not_saved(engine, config, monkeypatch) -> None:
    action = run(engine, config, "Theo dõi giúp tôi giá gói ở cữ").actions[0]

    def broken(*args):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr("bc02.dashboard.follows.Follows.toggle", broken)
    saved, message = commands.apply(engine, config, USER, action)
    assert not saved and "Chưa lưu được" in message and "disk" not in message


def test_silent_write_failure_is_not_reported_as_success(engine, config, monkeypatch) -> None:
    action = run(engine, config, "Theo dõi giúp tôi giá gói ở cữ").actions[0]
    monkeypatch.setattr("bc02.dashboard.follows.Follows.toggle", lambda *args: None)
    saved, message = commands.apply(engine, config, USER, action)
    assert not saved and "Chưa xác nhận" in message


def test_entity_follow_needs_a_profile_then_updates_it_once(engine, config) -> None:
    question = "Nhờ bạn theo dõi Merck Hàn Quốc"
    without = run(engine, config, question)
    assert not [a for a in without.actions if a.operation == "follow"]
    assert "cần hồ sơ" in without.text
    interests.create(engine, USER)
    action = run(engine, config, question).actions[0]
    assert (action.kind, action.target, action.country) == (
        "entity",
        "Merck Hàn Quốc",
        "Hàn Quốc",
    )
    for _ in range(2):
        saved, _message = commands.apply(engine, config, USER, action)
        assert saved
    assert [item.name for item in interests.load(engine, USER).watched_entities] == [
        "Merck Hàn Quốc"
    ]
    removal = run(engine, config, "Thôi không theo dõi Merck Hàn Quốc nữa")
    assert [a.operation for a in removal.actions] == ["unfollow"]
    assert interests.load(engine, USER).watched_entities
    saved, message = commands.apply(engine, config, USER, removal.actions[0])
    assert saved and message.startswith("Đã bỏ theo dõi")
    assert interests.load(engine, USER).watched_entities == []


def test_watched_question_keeps_filters_and_is_not_read_as_a_command(engine, config) -> None:
    reply = run(engine, config, "Theo dõi giúp tôi giá IVF ở Đài Loan")
    action = next(a for a in reply.actions if a.operation == "watch_question")
    assert detect(action.target) is None
    saved, message = commands.apply(engine, config, USER, action)
    assert saved and message.startswith("Đã lưu câu hỏi chờ")
    saved, message = commands.apply(engine, config, USER, action)
    assert saved and "đã được lưu trước đó" in message
    (item,) = pending(engine, USER)
    assert item.context["countries"] == ["Đài Loan"]
    assert item.context["domains"] == ["ho_tro_sinh_san"]


def test_status_lists_only_what_is_saved(engine, config) -> None:
    assert "chưa theo dõi mục nào" in run(engine, config, "Tôi đang theo dõi những gì?").text
    commands.reader_follows(engine, config, USER).toggle("o_cu/gia_goi_dich_vu", True)
    text = run(engine, config, "Tôi đang theo dõi những gì?").text
    assert "Giá và gói dịch vụ" in text and "Thực thể đang theo dõi" not in text


def test_updates_cite_changes_and_skip_repeated_coverage(engine, config) -> None:
    data = rows()
    old = next(row for row in data if not row["current"] and row["facts"])
    repeat = {
        **old,
        "week": max(row["week"] for row in data),
        "run_id": "repeat-run",
        "period_at": max(row["period_at"] for row in data),
        "current": True,
        "links": [*old["links"], "https://repeat.example.invalid/copy"],
    }
    changed, repeats = commands.changes_since_previous([old, repeat])
    assert changed == [] and repeats == 1
    updated = {
        **repeat,
        "facts": [{**old["facts"][0], "value": "999"}],
    }
    changed, repeats = commands.changes_since_previous([old, updated])
    assert repeats == 0 and "số liệu chưa nêu" in changed[0][1] and "999" in changed[0][1]


def test_updates_reply_cites_each_listed_story(engine, config) -> None:
    follows = commands.reader_follows(engine, config, USER)
    topic = next(f"{row['domain_id']}/{row['topics'][0]}" for row in rows() if row["topics"])
    follows.toggle(topic, True)
    reply = run(engine, config, "Có gì mới ở những chủ đề tôi theo dõi?")
    for source in reply.sources:
        assert f"[{source['n']}]" in reply.text and source["url"]


def test_this_one_follows_the_entities_of_the_cited_story(engine, config) -> None:
    row = next(row for row in rows() if len(row["facts"]) == 1)
    found = commands.resolve(
        "Theo dõi cái này giúp tôi", rows(), config, ChatContext(), [story_version(row)]
    )
    assert [item.target for item in found.targets] == [row["facts"][0]["entity"]]


def test_ask_answers_commands_without_a_model_and_keeps_refusals(engine, config) -> None:
    reply = ask(
        engine,
        config,
        NoModel(),
        None,
        USER,
        "session",
        "Tôi đang theo dõi những gì?",
        context=ChatContext(domains=("o_cu",)),
    )
    assert reply.intent == "track_status" and reply.context.domains == ("o_cu",)
    refused = ask(
        engine,
        config,
        NoModel(),
        None,
        USER,
        "session",
        "Theo dõi giúp tôi và khuyến nghị nên đầu tư vào đâu",
    )
    assert refused.status == "policy_refusal"


def test_an_unknown_name_is_not_replaced_by_the_open_article(engine, config) -> None:
    row = next(row for row in rows() if len(row["facts"]) == 1)
    opened = ChatContext(entity=story_version(row))
    reply = run(engine, config, "Theo dõi giúp tôi công ty Không Có Thật", context=opened)
    assert not reply.actions and "chưa xác định được" in reply.text
    # An empty object still refers to what is open.
    assert run(engine, config, "Theo dõi giúp mình nhé", context=opened).actions is not None
    found = commands.resolve("Theo dõi giúp mình nhé", rows(), config, opened).targets
    assert [item.target for item in found] == [row["facts"][0]["entity"]]


def test_tracking_an_entity_keeps_the_open_conversation_scope(engine, config) -> None:
    interests.create(engine, USER)
    reply = run(engine, config, "Nhờ bạn theo dõi Merck Hàn Quốc")
    assert reply.context == ChatContext()
    question = next(a for a in reply.actions if a.operation == "watch_question").target
    assert question.count("Hàn Quốc") == 1


def test_every_topic_choice_resolves_to_its_own_topic(engine, config) -> None:
    for key, topic in catalogue(config).items():
        choice = f"Theo dõi giúp tôi chủ đề {topic.name} · {topic.scope_name}"
        found = commands.resolve(choice, rows(), config, ChatContext()).targets
        assert [item.target for item in found] == [key], choice


def test_a_generic_fact_name_offers_distinct_catalogue_entities(engine, config) -> None:
    data = rows()
    generic = [
        {
            **data[0],
            "facts": [{**data[0]["facts"][0], "entity": name}],
            "country": "Hàn Quốc",
        }
        for name in ("Trung tâm ở cữ công lập", "trung tâm ở cữ công lập")
    ]
    reply = commands.handle(
        engine,
        config,
        USER,
        "Theo dõi giúp tôi trung tâm ở cữ công lập",
        [*data, *generic],
        ChatContext(),
    )
    assert len(reply.choices) >= 2
    assert len({choice.casefold() for choice in reply.choices}) == len(reply.choices)
    for choice in reply.choices:
        found = commands.resolve(choice, [*data, *generic], config, ChatContext()).targets
        assert len(found) == 1, choice


def test_case_variants_of_one_published_name_are_one_target(config) -> None:
    data = rows()
    variants = [
        {**data[0], "facts": [{**data[0]["facts"][0], "entity": name}]}
        for name in ("Nhà An Nhiên", "nhà an nhiên")
    ]
    found = commands.resolve("Theo dõi giúp tôi Nhà An Nhiên", variants, config, ChatContext())
    assert len(found.targets) == 1


def test_reextracted_wording_without_a_new_source_is_not_a_change() -> None:
    old = next(row for row in rows() if not row["current"] and row["facts"])
    again = {
        **old,
        "run_id": "again",
        "period_at": "2099-01-01T00:00:00+07:00",
        "week": "2099-01-01",
        "current": True,
        "summary": old["summary"] + " Diễn đạt khác.",
        "facts": [{**old["facts"][0], "entity": "Tên viết lại", "value": "999"}],
    }
    assert commands.changes_since_previous([old, again]) == ([], 1)
    more = {**again, "links": [*old["links"], "https://new.example.invalid/a"]}
    changed, _ = commands.changes_since_previous([old, more])
    assert "999" in changed[0][1]
    same_figure = {**more, "facts": [{**old["facts"][0], "entity": "Tên viết lại"}]}
    assert commands.changes_since_previous([old, same_figure]) == ([], 1)


def test_removing_something_not_followed_offers_no_other_removal(engine, config) -> None:
    commands.reader_follows(engine, config, USER).toggle("o_cu/gia_goi_dich_vu", True)
    reply = run(engine, config, "Thôi không theo dõi Merck Hàn Quốc nữa")
    assert not reply.actions and not reply.choices
    assert "không có trong danh sách theo dõi" in reply.text and "Merck" in reply.text


@pytest.mark.parametrize("case", NEGATIVES, ids=[case["id"] for case in NEGATIVES])
def test_ordinary_questions_about_monitoring_go_to_search(case) -> None:
    assert detect(case["question"]) is None


def test_a_question_without_any_target_is_left_to_search(engine, config) -> None:
    assert run(engine, config, "Theo dõi giúp tôi công ty Không Có Thật được không?") is None
    assert run(engine, config, "Theo dõi giúp tôi công ty Không Có Thật") is not None


@pytest.fixture
def approved_reset(monkeypatch):
    # Approved entities live in a process-wide list; each test starts from the YAML file only.
    monkeypatch.setattr(entity_catalog, "_approved", [])


def clinic_rows():
    """The golden rows plus one Vietnamese story naming a clinic that is not in the catalogue."""
    result = rows()
    extra = dict(next(row for row in result if row["current"]))
    extra.update(
        story_id="clinic-1",
        country="Việt Nam",
        title="Phòng khám Hoa Sen ra mắt gói thai sản",
        summary="Phòng khám Hoa Sen giới thiệu gói khám thai trọn gói.",
        facts=[],
    )
    return [*result, extra]


def test_watched_entity_matches_a_name_in_the_title_without_figures(config) -> None:
    row = clinic_rows()[-1]
    profile = interests.Profile(
        watched_entities=[interests.WatchedEntity(name="Phòng khám Hoa Sen", country="Việt Nam")]
    )
    catalog = entity_catalog.load_entities(config)
    assert interests.watched_names(row, profile, catalog) == ["Phòng khám Hoa Sen"]
    # Only whole words count: "Hoa Se" is not "Hoa Sen", and another country never matches.
    for item in (
        interests.WatchedEntity(name="Hoa Se", country=""),
        interests.WatchedEntity(name="Phòng khám Hoa Sen", country="Nhật Bản"),
    ):
        other = interests.Profile(watched_entities=[item])
        assert interests.watched_names(row, other, catalog) == []


def test_agent_offers_to_register_a_published_name_and_saves_only_on_click(
    engine, config, approved_reset
) -> None:
    interests.create(engine, USER)
    question = "tui muốn đăng kí Phòng khám Hoa Sen vào thực thể"
    actions, note, status = commands.propose_follow(
        engine,
        config,
        USER,
        question,
        "Phòng khám Hoa Sen",
        "entity",
        "",
        clinic_rows(),
        "facility",
    )
    assert status == "register_proposed"
    assert [(a.operation, a.target, a.country, a.category) for a in actions] == [
        ("register", "Phòng khám Hoa Sen", "Việt Nam", "facility"),
        ("follow", "Phòng khám Hoa Sen", "Việt Nam", ""),
    ]
    assert "1 tin đã xuất bản" in note and "Việt Nam" in note
    # Nothing is written before the click.
    assert entity_catalog.load_entities(config).canonical("Phòng khám Hoa Sen", "Việt Nam") is None
    for _ in range(2):
        saved, message = commands.apply(engine, config, USER, actions[0])
        assert saved and message.startswith("Đã thêm")
    entity = entity_catalog.load_entities(config).canonical("Phòng khám Hoa Sen", "Việt Nam")
    assert entity is not None and entity.kind == "facility"
    # Another process reads the same rows back from the database.
    entity_catalog._approved.clear()
    entity_catalog.refresh_approved(engine)
    assert entity_catalog.load_entities(config).canonical("phong kham hoa sen", "Việt Nam")
    # Once in the catalogue, the same request becomes a plain follow proposal.
    actions, _, status = commands.propose_follow(
        engine,
        config,
        USER,
        question,
        "Phòng khám Hoa Sen",
        "entity",
        "",
        clinic_rows(),
        "facility",
    )
    assert status == "proposed" and [a.operation for a in actions] == ["follow"]


@pytest.mark.parametrize(
    ("question", "name", "category"),
    [
        # The model named something the reader did not type.
        ("Có gì mới không?", "Phòng khám Hoa Sen", "facility"),
        # The reader typed it, but no published story names it.
        ("Thêm Phòng khám Cúc Vàng vào thực thể", "Phòng khám Cúc Vàng", "facility"),
        # A catalogue kind is required.
        ("Thêm Phòng khám Hoa Sen vào thực thể", "Phòng khám Hoa Sen", ""),
        # Excluded names stay out of the catalogue.
        ("Thêm Trung tâm ở cữ vào thực thể", "Trung tâm ở cữ", "facility"),
    ],
)
def test_register_needs_a_typed_published_name(
    engine, config, approved_reset, question, name, category
) -> None:
    actions, _, status = commands.propose_follow(
        engine, config, USER, question, name, "entity", "", clinic_rows(), category
    )
    assert status in {"unknown", "ambiguous"} and not actions


def test_register_is_off_without_the_flag(engine, config, approved_reset) -> None:
    config.pipeline.chatbot.companion.register_entities = False
    actions, _, status = commands.propose_follow(
        engine,
        config,
        USER,
        "Thêm Phòng khám Hoa Sen vào thực thể",
        "Phòng khám Hoa Sen",
        "entity",
        "",
        clinic_rows(),
        "facility",
    )
    assert status == "unknown" and not actions


def test_an_approved_row_that_clashes_with_the_file_is_skipped(
    engine, config, approved_reset
) -> None:
    with pytest.raises(ValueError):
        entity_catalog.approve_entity(engine, config, "Trung tâm ở cữ", "facility", "Hàn Quốc")
    entity_catalog._approved.append(
        entity_catalog.Entity(
            id="approved_clash", name="Merck Hàn Quốc", kind="company", country="Hàn Quốc"
        )
    )
    catalog = entity_catalog.load_entities(config)
    assert catalog.canonical("Merck Hàn Quốc", "Hàn Quốc").id == "merck_korea"


@pytest.mark.parametrize(
    "question",
    [
        "Tôi muốn đăng ký nhận báo cáo định kỳ nhóm kinh_doanh",
        "Hủy nhận báo cáo tuần cho hồ sơ này",
        "Thêm Phòng khám Hoa Sen vào thực thể theo dõi",
        "đăng kí Merck vào danh mục thực thể",
        "tôi muốn nhận tin của Merck",
        "Đăng ký nhận tin về giá ở cữ ở Nhật",
        "Phòng khám Hoa Sen có tin gì mới? Thêm vào thực thể theo dõi giúp tôi",
    ],
)
def test_is_action_request_matches_subscription_and_entity_commands(question: str) -> None:
    assert is_action_request(question)


def test_is_action_request_skips_ordinary_questions() -> None:
    for case in [*NEGATIVES, *(item for item in CASES if item["expected"] is None)]:
        assert not is_action_request(case["question"]), case["question"]


def test_propose_report_subscription_and_apply_never_expose_emails(
    engine, config, monkeypatch
) -> None:
    monkeypatch.setenv(
        "REPORT_RECIPIENT_GROUPS",
        json.dumps(
            {
                "kinh_doanh": ["secret-biz@corp.invalid"],
                "san_pham": ["secret-pm@corp.invalid"],
            }
        ),
    )
    actions, note, status = commands.propose_report_subscription(
        engine, config, USER, "Đăng ký nhận báo cáo tuần", "kinh_doanh", "Khối Kinh doanh"
    )
    assert not actions and status == "no_profile" and "hồ sơ" in note

    interests.create(engine, USER)
    actions, note, status = commands.propose_report_subscription(
        engine,
        config,
        USER,
        "Đăng ký gửi báo cáo tới [email]",
        "kinh_doanh",
        "user@corp.invalid",
    )
    assert status == "proposed" and len(actions) == 1
    assert (actions[0].operation, actions[0].target, actions[0].audience) == (
        "subscribe_report",
        "kinh_doanh",
        "",
    )
    assert "không lưu địa chỉ email" in note and "outbox" in note
    assert "secret-biz@corp.invalid" not in note and "user@corp.invalid" not in note
    assert interests.load(engine, USER).report_group == ""

    saved, msg = commands.apply(engine, config, USER, actions[0])
    assert saved and "kinh_doanh" in msg
    assert interests.load(engine, USER).report_group == "kinh_doanh"

    again, msg, status = commands.propose_report_subscription(
        engine, config, USER, "Đăng ký nhóm kinh_doanh", "kinh_doanh"
    )
    assert not again and status == "not_proposed" and "đã đăng ký" in msg

    unsub, _, status = commands.propose_report_subscription(
        engine, config, USER, "Hủy nhận báo cáo tuần", unsubscribe=True
    )
    assert status == "proposed" and unsub[0].operation == "unsubscribe_report"
    saved, _ = commands.apply(engine, config, USER, unsub[0])
    assert saved and interests.load(engine, USER).report_group == ""

    multi, note, status = commands.propose_report_subscription(
        engine, config, USER, "Tôi muốn đăng ký nhận báo cáo định kỳ"
    )
    assert status == "proposed" and {a.target for a in multi} == {"kinh_doanh", "san_pham"}
    assert "secret-biz@corp.invalid" not in note and "secret-pm@corp.invalid" not in note


def test_propose_report_subscription_handles_missing_or_bad_env(
    engine, config, monkeypatch
) -> None:
    interests.create(engine, USER)
    monkeypatch.delenv("REPORT_RECIPIENT_GROUPS", raising=False)
    actions, note, status = commands.propose_report_subscription(
        engine, config, USER, "Đăng ký nhận báo cáo tuần"
    )
    assert not actions and status == "no_groups" and "REPORT_RECIPIENT_GROUPS" in note

    monkeypatch.setenv("REPORT_RECIPIENT_GROUPS", "{bad-json")
    actions, _, status = commands.propose_report_subscription(
        engine, config, USER, "Đăng ký nhận báo cáo tuần"
    )
    assert not actions and status == "config_error"


def test_propose_watch_question_validates_and_saves_on_click(engine, config) -> None:
    interests.create(engine, USER)
    actions, note, status = commands.propose_watch_question(
        engine,
        config,
        USER,
        "Đăng ký nhận tin về giá ở cữ tại Hàn Quốc",
        "Giá gói ở cữ tại Hàn Quốc có thay đổi gì mới",
        "Hàn Quốc",
        "o_cu",
    )
    assert status == "proposed" and len(actions) == 1
    assert actions[0].operation == "watch_question"
    assert pending(engine, USER) == []
    assert "outbox" not in note and "mục Tôi" in note

    saved, msg = commands.apply(engine, config, USER, actions[0])
    assert saved and msg.startswith("Đã lưu câu hỏi chờ")
    assert len(pending(engine, USER)) == 1

    dup, _, status = commands.propose_watch_question(
        engine,
        config,
        USER,
        "Đăng ký nhận tin",
        "Giá gói ở cữ tại Hàn Quốc có thay đổi gì mới?",
        "Hàn Quốc",
        "o_cu",
    )
    assert not dup and status == "not_proposed"

    bad_refusal, _, status = commands.propose_watch_question(
        engine, config, USER, "Theo dõi", "Có nên đầu tư trung tâm ở cữ không?"
    )
    assert not bad_refusal and status == "invalid"

    bad_cmd, _, status = commands.propose_watch_question(
        engine, config, USER, "Theo dõi", "Theo dõi giúp tôi Merck Hàn Quốc"
    )
    assert not bad_cmd and status == "invalid"
