"""Check the chart specs, diagram boundaries and Streamlit message rendering."""

import json
import re

from streamlit.testing.v1 import AppTest

from bc02.chat.visuals import VisualSpec, reformat_visual
from bc02.config import ChatVisualSettings
from bc02.dashboard.chat_visuals import chart_for, source_flow_spec, visual_csv

FLOW_ROWS = (
    {"role": "Báo chí", "host": "a.example.invalid", "date": "2026-11-10", "label": "Báo chí"},
    {"role": "Cộng đồng", "host": "b.example.invalid", "date": "2026-11-12", "label": "Cộng đồng"},
)
WEEKLY = VisualSpec(
    "line_weekly",
    "Số tin đã xuất bản theo tuần",
    tuple(
        {"week": week, "value": count, "unit": "tin", "source_number": 1 if count else None}
        for week, count in [
            ("2026-11-02", 1),
            ("2026-11-09", None),
            ("2026-11-16", 0),
            ("2026-11-23", 2),
        ]
    ),
    "tin",
    "Kỳ báo cáo",
    "Số tin",
    source_numbers=(1,),
)


def test_weekly_chart_keeps_zero_and_a_gap_in_vega_spec():
    chart = chart_for(WEEKLY).to_dict(validate=True)
    points = next(iter(chart["datasets"].values()))
    assert [row["Số tin"] for row in points] == [1, None, 0, 2]
    assert chart["layer"][0]["mark"]["invalid"] == "break-paths-show-domains"


def test_weekly_column_view_keeps_dated_columns_and_the_missing_week():
    # Audit 24/11/2026: horizontal bars cut "05/10/2026 – 11…" and dropped the empty week.
    columns = reformat_visual(WEEKLY, "bar")
    chart = chart_for(columns).to_dict(validate=True)
    points = next(iter(chart["datasets"].values()))
    assert [row["Tuần"] for row in points] == ["02/11/26", "09/11/26", "16/11/26", "23/11/26"]
    assert [row["Số tin"] for row in points] == [1, None, 0, 2]
    bars, _, missing = chart["layer"]
    assert bars["encoding"]["x"]["field"] == "Tuần" and bars["encoding"]["y"]["field"] == "Số tin"
    assert bars["encoding"]["y"]["axis"]["format"] == ",~f"
    assert missing["mark"]["text"] == "Chưa có"


def test_bar_axis_never_uses_exponent_labels():
    spec = VisualSpec("bar_category", "Số tin", ({"label": "Hàn Quốc", "value": 180},), "tin")
    chart = chart_for(spec).to_dict(validate=True)
    assert "~g" not in json.dumps(chart)


def test_timeline_tooltip_uses_literal_text_and_a_short_point_label():
    title = '<img src="x" onerror="alert(1)"> Một tiêu đề rất dài'
    spec = VisualSpec("timeline", "Mốc", ({"date": "2026-11-10", "label": title},))
    chart = chart_for(spec).to_dict(validate=True)
    row = next(iter(chart["datasets"].values()))[0]
    assert "<img" not in json.dumps(chart) and "‹img" in row["title"]
    assert len(row["label"]) <= 18
    ticks = chart["layer"][0]["encoding"]["x"]["axis"]["values"]
    assert ticks == [{"year": 2026, "month": 11, "date": 10, "utc": True}]


def test_flow_hard_limits_the_labels_and_nodes_before_generating_syntax():
    payload = '%%{init}%% click n0 href "https://example.invalid" <img src=bad>'
    attacker = FLOW_ROWS[0] | {"role": payload, "host": payload, "label": payload, "title": payload}
    settings = ChatVisualSettings(max_flow_nodes=2, max_label_chars=25)
    for dot in (False, True):
        body, alt_text = source_flow_spec((attacker, *FLOW_ROWS), settings, dot=dot)
        assert len(re.findall(r"^  n\d+ ?\[", body, flags=re.MULTILINE)) == 2
        for token in ("click", "https://", "href", "<img", "%%{init}"):
            assert token not in body + alt_text
        assert all(
            len(label) <= settings.max_label_chars
            for label in re.findall(r'"([^"\n]*\d{4})"', body)
        )


def test_render_visual_payload_and_change_format_after_rerun():
    app = AppTest.from_string(
        """
import streamlit as st
from bc02.dashboard.chat import render_message

render_message("assistant", "Kết quả đã kiểm chứng", st.session_state["payload"], index=2)
""",
        default_timeout=30,
    )
    app.session_state["payload"] = {
        "sources": [
            {
                "n": 1,
                "kind": "fact",
                "text": "Số tin trong kỳ",
                "title": "Số tin",
                "visual_data": True,
                "links": ["https://a.example.invalid/story"],
            }
        ],
        "visuals": (
            WEEKLY,
            VisualSpec("source_flow", "Thứ tự nguồn", FLOW_ROWS),
            VisualSpec("table", "Giá theo nước", ({"value": "3.800.000", "unit": "KRW"},)),
            VisualSpec(
                "table",
                "Kỳ còn thiếu",
                notes=("Chưa có kỳ đã xuất bản.",),
                empty_reason="no_snapshot_for_week",
            ),
        ),
    }
    app.run()
    assert not app.exception
    assert len(app.get("vega_lite_chart")) == 1
    assert any("flowchart LR" in item.value for item in app.markdown)
    assert any(item.value == "Nguồn: [1]" for item in app.caption)
    assert app.get("link_button")[0].proto.url == "https://a.example.invalid/story"
    assert all("Số tin trong kỳ" not in item.value for item in app.markdown)
    assert len([item for item in app.expander if item.label.startswith("Nguồn đối chiếu")]) == 1
    assert len([item for item in app.expander if not item.label.startswith("Nguồn đối chiếu")]) == 3
    assert any("Chưa có kỳ đã xuất bản." in item.proto.body for item in app.get("html"))
    app.button_group(key="chat-visual-2-0-mode").set_value("table").run()
    assert not app.exception and len(app.get("vega_lite_chart")) == 0
    assert app.session_state["payload"]["visuals"][0] == WEEKLY
    app.button_group(key="chat-visual-2-0-mode").set_value("bar").run()
    assert not app.exception and len(app.get("vega_lite_chart")) == 1


def test_csv_publishes_visible_values_and_neutralizes_formulas():
    exported = visual_csv(["Số tin", "Nguồn"], [["0", "[1]"], [" =1+1", "[2]"]])
    assert exported.decode("utf-8-sig").splitlines() == ["Số tin,Nguồn", "0,[1]", "' =1+1,[2]"]
