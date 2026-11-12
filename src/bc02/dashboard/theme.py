"""Shared visual language for the internal research workspace."""

import re
from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st


def design_assets() -> Path:
    """Find wheel-bundled assets or the source checkout's design system."""
    bundled = Path(__file__).with_name("design_system")
    return bundled if bundled.is_dir() else Path(__file__).resolve().parents[3] / "design-system"


@lru_cache(maxsize=1)
def design_styles() -> str:
    """Embed licensed fonts so rendering needs no external font requests."""
    assets = design_assets()
    fonts = (assets / "fonts.css").read_text(encoding="utf-8")

    def embed_font(match: re.Match[str]) -> str:
        encoded = b64encode((assets / match.group(1)).read_bytes()).decode("ascii")
        return f"url(data:font/woff2;base64,{encoded})"

    fonts = re.sub(r"url\((fonts/[a-z0-9-]+\.woff2)\)", embed_font, fonts)
    tokens = (assets / "tokens.css").read_text(encoding="utf-8")
    dashboard = (assets / "dashboard.css").read_text(encoding="utf-8")
    return f"<style>{fonts}\n{tokens}\n{dashboard}</style>"


def design_color(name: str) -> str:
    """Use the same color token for native charts and CSS components."""
    tokens = (design_assets() / "tokens.css").read_text(encoding="utf-8")
    match = re.search(rf"--color-{re.escape(name)}:\s*([^;]+);", tokens)
    if match is None:
        raise ValueError(f"Unknown design color: {name}")
    return match.group(1).strip()


def apply_theme() -> None:
    # Only packaged project CSS reaches this renderer, never article or model text.
    st.markdown(design_styles(), unsafe_allow_html=True)


def empty_state(title: str, description: str) -> None:
    st.html(
        f'<div class="empty-state"><strong>{escape(title)}</strong>'
        f"<p>{escape(description)}</p></div>"
    )


def loading_html(label: str) -> str:
    """Pulsing dots beside a status label, shown while an answer is being prepared."""
    return (
        '<div class="loading-state" role="status"><span class="loading-dots" aria-hidden="true">'
        f"<span></span><span></span><span></span></span>{escape(label)}</div>"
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


def story_card(title: str, summary: str, kicker: str, meta: str, score: str, flag: str) -> None:
    """Compact overview card text; long title and summary are clamped by dashboard.css."""
    # Article and model output must never be interpreted as HTML.
    badge = f'<span class="story-card-flag">{escape(flag)}</span>' if flag else ""
    st.html(
        f'<div class="story-card-head">'
        f'<span class="story-kicker">{escape(kicker)}</span>{badge}</div>'
        f'<div class="story-card-title" title="{escape(title, quote=True)}">{escape(title)}</div>'
        f'<div class="story-card-summary">{escape(summary)}</div>'
        f'<div class="story-card-meta"><span>{escape(meta)}</span>'
        f'<span class="story-card-score">{escape(score)}</span></div>'
    )


def story_content(title: str, summary: str, kicker: str) -> None:
    # Article and model output must never be interpreted as HTML.
    st.html(
        f'<div class="story-kicker">{escape(kicker)}</div>'
        f'<div class="story-title">{escape(title)}</div>'
        f'<div class="story-summary">{escape(summary)}</div>'
    )
