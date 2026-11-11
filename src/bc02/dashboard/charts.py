"""Altair charts drawn with the design tokens of the active light or dark theme."""

from collections.abc import Mapping, Sequence

import altair as alt
import streamlit as st

from bc02.dashboard.theme import design_color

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
            labelFont="Inter Tight",
            titleFont="Inter Tight",
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight=600,
        )
        .configure_legend(
            labelColor=text,
            titleColor=text,
            labelFont="Inter Tight",
            titleFont="Inter Tight",
            orient="bottom",
            symbolType="circle",
        )
    )
    return styled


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
            axis=alt.Axis(labelLimit=220, ticks=False, domain=False, labelPadding=8),
        ),
        x=alt.X("value:Q", title=None, axis=None, scale=alt.Scale(nice=False)),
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


def trend_chart(series: Mapping[str, Mapping[str, int]], topics: Sequence[str]) -> None:
    """Weekly counts per topic. Colors follow the topic's fixed slot, never its rank."""
    rows = [
        {"Chủ đề": topic, "Tuần": week, "Số tin": count}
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
        legend=alt.Legend(title=None, columns=2, labelLimit=260),
    )
    hover = alt.selection_point(fields=["Tuần"], nearest=True, on="pointerover", empty=False)
    base = alt.Chart({"values": rows}).encode(
        x=alt.X("Tuần:O", title="Tuần", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Số tin:Q", title="Số tin", axis=alt.Axis(tickMinStep=1)),
        color=color,
    )
    lines = base.mark_line(strokeWidth=2, interpolate="monotone")
    points = base.mark_point(size=64, filled=True, opacity=1).encode(
        tooltip=["Tuần:O", "Chủ đề:N", "Số tin:Q"]
    )
    text, _ = _ink()
    rule = (
        alt.Chart({"values": rows})
        .mark_rule(color=text, strokeWidth=1, opacity=0.35)
        .encode(x="Tuần:O")
        .transform_filter(hover)
    )
    selector = alt.Chart({"values": rows}).mark_rule(opacity=0).encode(x="Tuần:O").add_params(hover)
    chart = (lines + points + selector + rule).properties(height=300)
    st.altair_chart(_style(chart), use_container_width=True, theme=None)
