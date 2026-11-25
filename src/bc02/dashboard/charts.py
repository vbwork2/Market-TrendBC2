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


def _style(chart: alt.Chart | alt.LayerChart) -> alt.LayerChart:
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
    if not counts:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    st.altair_chart(
        bar_chart_spec(counts, measure, ordered=ordered, value_format=value_format, limit=limit),
        width="stretch",
        theme=None,
    )


def bar_chart_spec(
    counts: Mapping[str, int | float],
    measure: str,
    *,
    ordered: bool = False,
    value_format: str = ",",
    limit: int | None = None,
    category: str = "Nhóm",
    show_axis: bool = False,
) -> alt.LayerChart:
    if limit and len(counts) > limit:
        ranked = sorted(counts.items(), key=lambda item: -item[1])
        counts = dict(ranked[: limit - 1]) | {"Khác": sum(v for _, v in ranked[limit - 1 :])}
        ordered = True
    data = {"values": [{"label": k, "value": v} for k, v in counts.items()]}
    text, _ = _ink()
    bar = series_colors()[0]
    low, high = min(0, min(counts.values(), default=0)), max(0, max(counts.values(), default=0))
    # Reserve room for value labels without expanding the numeric domain as the card narrows.
    scale = (
        alt.Scale(nice=False, domain=[low, high + (high - low) * 0.6 or 1])
        if show_axis
        else alt.Scale(nice=False, padding=26)
    )
    number_axis = alt.Axis(
        tickCount=3,
        labelOverlap=True,
        # "~g" takes its precision from the tick step, so 100 and 200 read as 1e+2 and 2e+2.
        format="~s" if max(abs(low), high) >= 1000 else ",~f",
        tickMinStep=1
        if all(float(value).is_integer() for value in counts.values())
        else alt.Undefined,
    )
    base = alt.Chart(data).encode(
        y=alt.Y(
            "label:N",
            sort=list(counts) if ordered else "-x",
            title=None,
            axis=alt.Axis(
                labelLimit=100 if show_axis else 140, ticks=False, domain=False, labelPadding=8
            ),
        ),
        x=alt.X(
            "value:Q",
            title=measure if show_axis else None,
            axis=number_axis if show_axis else None,
            scale=scale,
        ),
        tooltip=[
            alt.Tooltip("label:N", title=category),
            alt.Tooltip("value:Q", title=measure, format=value_format),
        ],
    )
    bars = base.mark_bar(size=BAR_SIZE, cornerRadiusEnd=4, color=bar)
    labels = base.mark_text(align="left", dx=6, color=text, fontWeight=600).encode(
        text=alt.Text("value:Q", format=value_format)
    )
    chart = (bars + labels).properties(height=len(counts) * BAR_ROW + 8)
    return _style(chart)


def stacked_weeks(series: Mapping[str, Mapping[str, int]], legend: str, measure: str) -> None:
    """Weekly stacked bars per group, followed by the same numbers as a table."""
    groups = sorted(series)[:SERIES_SLOTS]
    weeks = sorted({week for counts in series.values() for week in counts})
    rows: list[dict[str, str | int]] = [
        {legend: group, "Tuần": week_range(week), "Bắt đầu": week, measure: series[group][week]}
        for group in groups
        for week in weeks
        if series[group].get(week)
    ]
    if not rows:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    st.altair_chart(stacked_weeks_spec(rows, groups, legend, measure), width="stretch", theme=None)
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


def stacked_weeks_spec(
    rows: list[dict[str, str | int]], groups: Sequence[str], legend: str, measure: str
) -> alt.LayerChart:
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
    return _style(chart)


def trend_chart(series: Mapping[str, Mapping[str, int]], topics: Sequence[str]) -> None:
    """Weekly counts per topic. Colors follow the topic's fixed slot, never its rank."""
    rows = trend_rows(series)
    if not rows:
        st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
        return
    st.altair_chart(trend_chart_spec(rows, topics), width="stretch", theme=None)
    with st.expander("Bảng số liệu theo tuần"):
        st.dataframe(rows, column_order=["Khoảng tuần", "Chủ đề", "Số tin"], hide_index=True)


def trend_rows(series: Mapping[str, Mapping[str, int | None]]) -> list[dict[str, str | int | None]]:
    starts = sorted({week for weeks in series.values() for week in weeks})
    labels = {week: date.fromisoformat(week).strftime("%d/%m/%y") for week in starts}
    return [
        {
            "Chủ đề": topic,
            "Tuần": labels[week],
            "Bắt đầu": week,
            "Khoảng tuần": week_range(week),
            "Số tin": count,
        }
        for topic, weeks in series.items()
        for week, count in weeks.items()
    ]


def trend_chart_spec(
    rows: list[dict[str, str | int | None]], topics: Sequence[str], *, show_legend: bool = True
) -> alt.LayerChart:
    by_week = sorted(rows, key=lambda row: str(row["Bắt đầu"]))
    starts = list(dict.fromkeys(str(row["Tuần"]) for row in by_week))
    domain = list(topics)[:SERIES_SLOTS]
    color = alt.Color(
        "Chủ đề:N",
        scale=alt.Scale(domain=domain, range=series_colors()[: len(domain)]),
        legend=alt.Legend(title=None, columns=1, labelLimit=225) if show_legend else None,
    )
    hover = alt.selection_point(fields=["Tuần"], nearest=True, on="pointerover", empty=False)
    week_axis = alt.X(
        "Tuần:O",
        title="Tuần bắt đầu",
        sort=starts,
        axis=alt.Axis(labelAngle=0, labelOverlap="greedy"),
    )
    base = alt.Chart({"values": rows}).encode(
        x=week_axis,
        y=alt.Y("Số tin:Q", title="Số tin", axis=alt.Axis(tickMinStep=1)),
        color=color,
    )
    lines = base.mark_line(strokeWidth=2, invalid="break-paths-show-domains").encode(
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
    return _style(chart)


def week_columns_chart(rows: list[dict[str, str | int | None]]) -> alt.LayerChart:
    """Weekly counts as dated columns; a week without a snapshot keeps its slot and a label."""
    text, grid = _ink()
    order = list(dict.fromkeys(str(row["Tuần"]) for row in rows))
    week_axis = alt.X(
        "Tuần:O", title="Tuần bắt đầu", sort=order, axis=alt.Axis(labelAngle=0, labelOverlap=True)
    )
    count = alt.Y(
        "Số tin:Q", title="Số tin", axis=alt.Axis(format=",~f", tickMinStep=1, tickCount=4)
    )
    base = alt.Chart({"values": rows}).encode(x=week_axis)
    observed = base.transform_filter("isValid(datum['Số tin'])")
    bars = observed.mark_bar(
        color=series_colors()[0], cornerRadiusTopLeft=4, cornerRadiusTopRight=4, width=BAR_SIZE * 2
    ).encode(
        y=count,
        tooltip=[alt.Tooltip("Khoảng tuần:N", title="Tuần"), alt.Tooltip("Số tin:Q", format=",")],
    )
    values = observed.mark_text(baseline="bottom", dy=-4, color=text, fontWeight=600).encode(
        y=count, text=alt.Text("Số tin:Q", format=",")
    )
    missing = (
        base.transform_filter("!isValid(datum['Số tin'])")
        .transform_calculate(zero="0")
        .mark_text(baseline="bottom", dy=-4, color=text, opacity=0.6, text="Chưa có")
        .encode(
            y=alt.Y("zero:Q"),
            tooltip=[alt.Tooltip("Khoảng tuần:N", title="Chưa có snapshot")],
        )
    )
    return _style((bars + values + missing).properties(height=260))


def timeline_chart(rows: list[dict[str, str]]) -> alt.LayerChart:
    """Use compact labels on the date axis and plain text in the tooltip."""
    dates = sorted({date.fromisoformat(row["date"]) for row in rows})
    ticks = [alt.DateTime(year=day.year, month=day.month, date=day.day, utc=True) for day in dates]
    base = alt.Chart({"values": rows}).encode(
        x=alt.X(
            "date:T",
            title="Ngày đăng",
            axis=alt.Axis(format="%d/%m/%y", labelOverlap=True, values=ticks),
            scale=alt.Scale(type="utc", padding=42),
        ),
        y=alt.Y("order:O", sort="descending", axis=None, title=None),
        tooltip=[
            alt.Tooltip("date:T", title="Ngày đăng", format="%d/%m/%Y"),
            alt.Tooltip("title:N", title="Tiêu đề"),
            alt.Tooltip("period:N", title="Kỳ"),
        ],
    )
    points = base.mark_point(size=68, filled=True, color=series_colors()[0])
    labels = base.mark_text(dy=-13, limit=112, color=_ink()[0]).encode(text="label:N")
    return _style((points + labels).properties(height=max(110, len(rows) * 30)))
