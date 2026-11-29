"""Locally packaged content for the unauthenticated entry screens."""

import re
from base64 import b64encode
from functools import lru_cache

import streamlit as st

from bc02.dashboard.theme import design_assets


@lru_cache(maxsize=8)
def entry_image_url(name: str) -> str:
    """Embed trusted local artwork for Streamlit's HTML renderer."""
    image = (design_assets() / "entry-media" / name).read_bytes()
    return f"data:image/webp;base64,{b64encode(image).decode('ascii')}"


@lru_cache(maxsize=1)
def landing_markup() -> str:
    markup = (design_assets() / "landing.html").read_text(encoding="utf-8")
    return re.sub(
        r'src="entry-media/([a-z-]+\.webp)"',
        lambda match: f'src="{entry_image_url(match.group(1))}"',
        markup,
    )


def render_landing() -> None:
    st.html(landing_markup())
