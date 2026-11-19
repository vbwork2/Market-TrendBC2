"""Altair charts drawn with the design tokens of the active light or dark theme."""

from collections.abc import Mapping, Sequence
from datetime import date

import altair as alt
import streamlit as st

from bc02.dashboard.theme import design_color
from bc02.pipeline.trends import week_range

BAR_SIZE = 16
BAR_ROW = 30
SERIES_SLOTS = 7


def _prefix() -> str:
    # Tests and bare runs have no browser theme; the light tokens are the default.
    theme = getattr(st.context, "theme", None)
    return "dark-" if getattr(theme, "type", None) == "dark" else ""


def _ink() -> tuple[str, str]:
    """Return the text color and a recessive grid color for the active mode."""
    prefix = _prefix()
    text = design_color(f"{prefix}text")
    # Vega draws on a canvas, so the grid uses an 8-digit hex instead of color-mix().
    return text, f"{text}24"


def series_colors() -> list[str]:
    prefix = _prefix()
    return [design_color(f"{prefix}chart-{slot}") for slot in range(1, SERIES_SLOTS + 1)]


def _style(chart: alt.LayerChart) -> alt.LayerChart:
    text, grid = _ink()
    styled: alt.LayerChart = (
        chart.configure(background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=text,
            titleColor=text,
            gridColor=grid,
            domainColor=grid,
            tickColor=grid,
            labelFont="Inter",
            titleFont="Inter",
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight=600,
        )
        .configure_legend(
            labelColor=text,
            titleColor=text,
            labelFont="Inter",
            titleFont="Inter",
            orient="bottom",
            symbolType="circle",
        )
    )
    return styled


def scope_chart(counts: Mapping[str, int]) -> None:
    values = [{"Scope": name, "Số tin": count} for name, count in counts.items()]
    text, _ = _ink()
    base = alt.Chart({"values": values}).encode(
        x=alt.X(
            "Scope:N",
            sort=list(counts),
            title=None,
            axis=alt.Axis(labelAngle=0, labelLimit=135, labelPadding=10, ticks=False),
        ),
        y=alt.Y(
            "Số tin:Q",
            title=None,
            axis=alt.Axis(tickMinStep=1, tickCount=5),
            scale=alt.Scale(domainMin=0, domainMax=max(counts.values(), default=0) * 1.2 or 1),
        ),
        tooltip=["Scope:N", "Số tin:Q"],
    )
    bars = base.mark_bar(
        size=42,
        cornerRadiusTopLeft=4,
        cornerRadiusTopRight=4,
        color=design_color(f"{_prefix()}primary"),
    )
    labels = base.mark_text(dy=-11, color=text, fontWeight=600).encode(text="Số tin:Q")
    st.altair_chart(_style((bars + labels).properties(height=245)), width="stretch", theme=None)


def bar_chart(
    counts: Mapping[str, int | float],
    measure: str = "Số lượng",
    *,
    ordered: bool = False,
    value_format: str = ",",
    limit: int | None = None,
) -> None:
    """Horizontal bars with direct value labels; sorted by size unless the order matters.

    With a limit, the largest groups are kept and the long tail is summed into "Khác".
    """
    if limit and len(counts) > limit:
        ranked = sorted(counts.items(), key=lambda item: -item[1])
        counts = dict(ranked[: limit - 1]) | {"Khác": sum(v for _, v in ranked[limit - 1 :])}
        ordered = True
    data = {"values": [{"label": k, "value": v} for k, v in counts.items()]}
    if not counts:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    text, _ = _ink()
    bar = design_color(f"{_prefix()}primary")
    base = alt.Chart(data).encode(
        y=alt.Y(
            "label:N",
            sort=list(counts) if ordered else "-x",
            title=None,
            axis=alt.Axis(labelLimit=140, ticks=False, domain=False, labelPadding=8),
        ),
        x=alt.X("value:Q", title=None, axis=None, scale=alt.Scale(nice=False, padding=26)),
        tooltip=[
            alt.Tooltip("label:N", title="Nhóm"),
            alt.Tooltip("value:Q", title=measure, format=value_format),
        ],
    )
    bars = base.mark_bar(size=BAR_SIZE, cornerRadiusEnd=4, color=bar)
    labels = base.mark_text(align="left", dx=6, color=text, fontWeight=600).encode(
        text=alt.Text("value:Q", format=value_format)
    )
    chart = (bars + labels).properties(height=len(counts) * BAR_ROW + 8)
    st.altair_chart(_style(chart), use_container_width=True, theme=None)


def stacked_weeks(series: Mapping[str, Mapping[str, int]], legend: str, measure: str) -> None:
    """Weekly stacked bars per group, followed by the same numbers as a table."""
    groups = sorted(series)[:SERIES_SLOTS]
    weeks = sorted({week for counts in series.values() for week in counts})
    rows = [
        {legend: group, "Tuần": week_range(week), "Bắt đầu": week, measure: series[group][week]}
        for group in groups
        for week in weeks
        if series[group].get(week)
    ]
    if not rows:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    color = alt.Color(
        f"{legend}:N",
        scale=alt.Scale(domain=groups, range=series_colors()[: len(groups)]),
        legend=alt.Legend(title=None, columns=1, labelLimit=225),
    )
    chart = (
        alt.Chart({"values": rows})
        .mark_bar(size=BAR_SIZE * 2)
        .encode(
            x=alt.X("Bắt đầu:O", title="Tuần bắt đầu", axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{measure}:Q", title=measure, axis=alt.Axis(tickMinStep=1)),
            color=color,
            tooltip=[alt.Tooltip("Tuần:N"), f"{legend}:N", f"{measure}:Q"],
        )
        .properties(height=260)
    )
    st.altair_chart(_style(chart), use_container_width=True, theme=None)
    with st.expander("Bảng số liệu của biểu đồ"):
        st.dataframe(
            [
                {
                    "Tuần": week_range(week),
                    **{group: series[group].get(week, 0) for group in groups},
                }
                for week in weeks
            ],
            hide_index=True,
        )


def trend_chart(series: Mapping[str, Mapping[str, int]], topics: Sequence[str]) -> None:
    """Weekly counts per topic. Colors follow the topic's fixed slot, never its rank."""
    starts = sorted({week for weeks in series.values() for week in weeks})
    labels = {week: date.fromisoformat(week).strftime("%d/%m/%y") for week in starts}
    rows = [
        {"Chủ đề": topic, "Tuần": labels[week], "Khoảng tuần": week_range(week), "Số tin": count}
        for topic, weeks in series.items()
        for week, count in weeks.items()
    ]
    if not rows:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    domain = list(topics)[:SERIES_SLOTS]
    color = alt.Color(
        "Chủ đề:N",
        scale=alt.Scale(domain=domain, range=series_colors()[: len(domain)]),
        legend=alt.Legend(title=None, columns=1, labelLimit=225),
    )
    hover = alt.selection_point(fields=["Tuần"], nearest=True, on="pointerover", empty=False)
    week_axis = alt.X(
        "Tuần:O",
        title="Tuần bắt đầu",
        sort=list(labels.values()),
        axis=alt.Axis(labelAngle=0, labelOverlap="greedy"),
    )
    base = alt.Chart({"values": rows}).encode(
        x=week_axis,
        y=alt.Y("Số tin:Q", title="Số tin", axis=alt.Axis(tickMinStep=1)),
        color=color,
    )
    lines = base.mark_line(strokeWidth=2).encode(
        strokeDash=alt.StrokeDash("Chủ đề:N", scale=alt.Scale(domain=domain), legend=None)
    )
    points = base.mark_point(size=64, filled=True, opacity=1).encode(
        tooltip=[alt.Tooltip("Khoảng tuần:N", title="Tuần"), "Chủ đề:N", "Số tin:Q"]
    )
    text, _ = _ink()
    rule = (
        alt.Chart({"values": rows})
        .mark_rule(color=text, strokeWidth=1, opacity=0.35)
        .encode(x=week_axis)
        .transform_filter(hover)
    )
    selector = (
        alt.Chart({"values": rows}).mark_rule(opacity=0).encode(x=week_axis).add_params(hover)
    )
    chart = (lines + points + selector + rule).properties(height=300)
    st.altair_chart(_style(chart), use_container_width=True, theme=None)
    with st.expander("Bảng số liệu theo tuần"):
        st.dataframe(rows, column_order=["Khoảng tuần", "Chủ đề", "Số tin"], hide_index=True)
