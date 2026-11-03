"""Shared visual language for the internal research workspace."""

from html import escape

import streamlit as st

STYLE = """
<style>
:root { --ink: #19352f; --muted: #65766f; --accent: #137766; }
.stApp { background: #f6f7f3; color: var(--ink); }
.block-container { max-width: 1440px; padding: 4.8rem 2.6rem 4rem; }
[data-testid="stHeader"] { background: #f6f7f3; }
[data-testid="stSidebar"] { background: #e9eee7; border-right: 1px solid #d6dfd5; }
[data-testid="stSidebar"] .block-container { padding-top: 2rem; }
h1, h2, h3 { color: var(--ink); letter-spacing: -.035em; }
h1 { font-size: 2.35rem !important; line-height: 1.15 !important; }
h2 { font-size: 1.6rem !important; }
h3 { font-size: 1.12rem !important; }
[data-testid="stMetric"] {
    background: #fff; border: 1px solid #dde4da; border-radius: 14px; padding: 18px 20px;
}
[data-testid="stMetricLabel"] { color: var(--muted); }
[data-testid="stMetricValue"] { color: var(--ink); font-variant-numeric: tabular-nums; }
[data-testid="stVerticalBlockBorderWrapper"] > div { border-radius: 14px; }
[data-testid="stExpander"] { background: #fff; border-radius: 12px; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
.stButton > button, .stDownloadButton > button, .stLinkButton > a {
    border-radius: 8px; font-weight: 600; min-height: 42px;
}
button[kind="primary"] { background: #137766; border-color: #137766; }
button:focus-visible, a:focus-visible { outline: 3px solid #b2712d !important; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: .4rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    background: #f5f7f2; border-radius: 8px; padding: .6rem .8rem; margin: 0; width: 100%;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: #d3e5da; color: #155c4c;
}
.brand { padding: 0 0 1.6rem; }
.brand-name { font-size: 1.8rem; font-weight: 800; letter-spacing: -.07em; }
.brand-name span { color: #137766; }
.brand-sub { color: #65766f; font-size: .8rem; letter-spacing: .08em; margin-top: .3rem; }
.workspace-hero {
    border: 1px solid #d6e1d5; border-radius: 18px; padding: 26px 30px;
    margin: 0 0 1.6rem; background: linear-gradient(115deg, #e8f0e6, #f1f4ec 65%, #f5eadb);
}
.eyebrow { color: #47705e; font-size: .72rem; letter-spacing: .13em; font-weight: 700; }
.hero-title { font-size: 1.9rem; font-weight: 700; letter-spacing: -.045em; margin: .4rem 0; }
.hero-description { color: #566b5e; max-width: 780px; line-height: 1.65; }
.pipeline-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(125px, 1fr));
    gap: 16px; margin-bottom: 1rem; }
.step-card { border-top: 3px solid #c9d6ca; padding: 12px 0; min-height: 100px; }
.step-card[data-state="Đạt"] { border-top-color: #137766; }
.step-label { font-weight: 700; margin: .5rem 0 .3rem; }
.step-state { font-size: .7rem; text-transform: uppercase; letter-spacing: .05em; color: #65766f; }
.step-note { font-size: .82rem; color: #65766f; }
.empty-state { padding: 38px 25px; text-align: center; border: 1px dashed #becfc0;
    border-radius: 14px; background: #f0f4ed; margin: 1rem 0; }
.empty-state strong { display: block; font-size: 1.1rem; margin-bottom: .6rem; }
.empty-state p { color: #65766f; margin: 0; }
.story-kicker { color: #537562; font-size: .75rem; font-weight: 650; letter-spacing: .03em; }
.story-title { font-size: 1.17rem; font-weight: 650; line-height: 1.5; margin: .4rem 0 .8rem; }
.story-summary { color: #40564b; line-height: 1.75; white-space: pre-wrap; }
@media (max-width: 760px) {
    .block-container { padding: 4.4rem 1rem 3rem; }
    .workspace-hero { padding: 20px; }
    .hero-title { font-size: 1.5rem; }
    [data-testid="stMetric"] { padding: 12px; }
    .step-card { min-height: 65px; }
}
</style>
"""


def apply_theme() -> None:
    st.html(STYLE)


def brand() -> None:
    st.html(
        '<div class="brand"><div class="brand-name">BC<span>02</span></div>'
        '<div class="brand-sub">MARKET INTELLIGENCE</div></div>'
    )


def hero(title: str, description: str) -> None:
    st.html(
        '<div class="workspace-hero"><div class="eyebrow">KHÔNG GIAN NGHIÊN CỨU / BC02</div>'
        f'<div class="hero-title">{escape(title)}</div>'
        f'<div class="hero-description">{escape(description)}</div></div>'
    )


def empty_state(title: str, description: str) -> None:
    st.html(
        f'<div class="empty-state"><strong>{escape(title)}</strong>'
        f"<p>{escape(description)}</p></div>"
    )


def step_cards(states: list[tuple[str, str, str]]) -> None:
    cards = "".join(
        f'<div class="step-card" data-state="{escape(state, quote=True)}">'
        f'<div class="step-state">Bước {number:02d} · {escape(state)}</div>'
        f'<div class="step-label">{escape(label)}</div>'
        f'<div class="step-note">{escape(note)}</div></div>'
        for number, (label, state, note) in enumerate(states, start=1)
    )
    st.html(f'<div class="pipeline-grid">{cards}</div>')


def story_content(title: str, summary: str, kicker: str) -> None:
    # Article and model output must never be interpreted as HTML.
    st.html(
        f'<div class="story-kicker">{escape(kicker)}</div>'
        f'<div class="story-title">{escape(title)}</div>'
        f'<div class="story-summary">{escape(summary)}</div>'
    )
