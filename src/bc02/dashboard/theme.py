"""Shared visual language for the internal research workspace."""

import re
from base64 import b64encode
from functools import lru_cache
from hashlib import sha256
from html import escape
from pathlib import Path

import streamlit as st

THEME_LABELS = {"light": "Sáng", "auto": "Tự động", "dark": "Tối"}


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
    dashboard = dashboard.replace(
        'url("assistant-mark.svg")', f'url("{asset_data_url("assistant-mark.svg")}")'
    )
    return f"<style>{fonts}\n{tokens}\n{dashboard}</style>"


@lru_cache(maxsize=1)
def brand_mark() -> str:
    """Inline the logo icon so its gradient can follow the theme's ink color."""
    svg = (design_assets() / "brand-mark.svg").read_text(encoding="utf-8")
    return svg.replace('width="64" height="64" ', 'aria-hidden="true" ', 1).replace(
        ' role="img" aria-label="Market Trends"', "", 1
    )


@lru_cache(maxsize=4)
def asset_data_url(name: str) -> str:
    """Load a packaged SVG asset without making an external request."""
    encoded = b64encode((design_assets() / name).read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def design_color(name: str) -> str:
    """Use the same color token for native charts and CSS components."""
    tokens = (design_assets() / "tokens.css").read_text(encoding="utf-8")
    match = re.search(rf"--color-{re.escape(name)}:\s*([^;]+);", tokens)
    if match is None:
        raise ValueError(f"Unknown design color: {name}")
    return match.group(1).strip()


def workspace_theme() -> str:
    mode = st.session_state.get("workspace_theme")
    return mode if isinstance(mode, str) and mode in THEME_LABELS else "light"


def theme_prefix() -> str:
    mode = workspace_theme()
    if mode == "auto":
        browser_theme = getattr(st.context, "theme", None)
        mode = "dark" if getattr(browser_theme, "type", None) == "dark" else "light"
    return "dark-" if mode == "dark" else ""


def apply_theme() -> None:
    # Only packaged project CSS reaches this renderer, never article or model text.
    mode = workspace_theme()
    scheme = "light dark" if mode == "auto" else mode
    # Streamlit sets its own color scheme on the app and sidebar containers.
    st.html(
        f"{design_styles()}<style>"
        ":root:root, :root .stApp, .stApp [data-testid='stSidebar'] "
        f"{{ color-scheme: {scheme}; }}</style>"
    )


def render_theme_picker() -> None:
    def save_theme() -> None:
        # The widget can disappear during navigation, so keep the choice separately.
        st.session_state["workspace_theme"] = st.session_state["workspace-theme-picker"]

    st.segmented_control(
        "Chế độ màu",
        list(THEME_LABELS),
        default=workspace_theme(),
        format_func=THEME_LABELS.__getitem__,
        key="workspace-theme-picker",
        label_visibility="collapsed",
        required=True,
        on_change=save_theme,
    )


def empty_state(title: str, description: str) -> None:
    st.html(
        f'<div class="empty-state"><strong>{escape(title)}</strong>'
        f"<p>{escape(description)}</p></div>"
    )


def badge_html(label: str, tone: str = "neutral") -> str:
    return (
        f'<span class="status-badge" data-tone="{escape(tone, quote=True)}">{escape(label)}</span>'
    )


def metric_cards(items: list[tuple[str, int | float | str]]) -> None:
    # Several metric rows can share one page (Vận hành hệ thống), so the key follows the labels.
    labels = "|".join(label for label, _ in items)
    with st.container(key=f"layout-metrics-{sha256(labels.encode()).hexdigest()[:8]}"):
        for label, value in items:
            st.metric(label, value)


def step_cards(states: list[tuple[str, str, str]]) -> None:
    tones = {"Đạt": "success", "Một phần": "warning", "Chưa đạt": "neutral"}
    cards = "".join(
        f'<div class="step-card"><div class="step-state">{badge_html(state, tones[state])}</div>'
        f'<div class="step-label">{escape(label)}</div>'
        f'<div class="step-note">{escape(note)}</div></div>'
        for label, state, note in states
    )
    st.html(f'<div class="pipeline-grid">{cards}</div>')


def story_card(
    title: str, summary: str, kicker: str, meta: str, published: str, score: str, flag: str
) -> None:
    """Compact story card text with title and summary clamped by dashboard.css."""
    # Article and model output must never be interpreted as HTML.
    badge = f'<span class="story-card-flag">{badge_html(flag, "warning")}</span>' if flag else ""
    st.html(
        f'<div class="story-card-head">'
        f'<span class="story-kicker">{escape(kicker)}</span>{badge}</div>'
        f'<div class="story-card-title" title="{escape(title, quote=True)}">{escape(title)}</div>'
        f'<div class="story-card-summary">{escape(summary)}</div>'
        f'<div class="story-card-meta"><span>{escape(meta)} · '
        f'<span class="story-card-date">{escape(published)}</span></span>'
        f'<span class="story-card-score">{escape(score)}</span></div>'
    )
