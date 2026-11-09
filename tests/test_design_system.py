"""The dashboard uses the same locally packaged design assets in every environment."""

import re
import tomllib
from base64 import b64decode
from pathlib import Path

import pytest

from bc02.dashboard import icons, theme
from bc02.dashboard.app import PAGES


def test_styles_embed_local_fonts_and_resolve_every_custom_property(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    styles = theme.design_styles()
    assert "data:font/woff2;base64," in styles
    assert "https://" not in re.sub(r"/\*.*?\*/", "", styles, flags=re.S)
    assert "url(fonts/" not in styles
    definitions = set(re.findall(r"(--[\w-]+)\s*:", styles))
    references = set(re.findall(r"var\((--[\w-]+)", styles))
    assert references <= definitions
    rendered = []
    monkeypatch.setattr(
        theme.st, "markdown", lambda body, **options: rendered.append((body, options))
    )
    theme.apply_theme()
    assert rendered == [(styles, {"unsafe_allow_html": True})]


@pytest.mark.parametrize(("mode", "prefix"), [("light", ""), ("dark", "dark-")])
def test_native_streamlit_palette_matches_the_shared_tokens(mode, prefix):
    settings = tomllib.loads(Path(".streamlit/config.toml").read_text(encoding="utf-8"))["theme"]
    for setting, token in {
        "primaryColor": "primary",
        "backgroundColor": "background",
        "secondaryBackgroundColor": "surface",
        "textColor": "text",
    }.items():
        assert settings[mode][setting] == theme.design_color(f"{prefix}{token}")
    chart_colors = settings[mode]["chartCategoricalColors"]
    assert chart_colors[0] == theme.design_color(f"{prefix}primary")
    assert len(set(chart_colors)) >= 6
    with pytest.raises(ValueError, match="Unknown design color"):
        theme.design_color("missing")


def test_sidebar_brand_renders_the_local_logo_and_title(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    rendered = []
    monkeypatch.setattr(theme.st, "html", rendered.append)
    theme.brand()
    (markup,) = rendered
    match = re.search(
        r'<img class="brand-logo" src="data:image/svg\+xml;base64,([^"]+)" alt="BC02">',
        markup,
    )
    assert match is not None
    assert b64decode(match[1]) == (theme.design_assets() / "brand-mark.svg").read_bytes()
    assert '<div class="brand-title">Market Trends</div>' in markup
    assert "market intelligence" not in markup.lower()


def test_sidebar_assigns_a_distinct_icon_to_each_radio_option(monkeypatch):
    rendered = []
    monkeypatch.setattr(icons.st, "html", rendered.append)
    icons.render_navigation_icons(PAGES)
    (style,) = rendered
    urls = [icons.icon_url(page, "black") for page in PAGES]
    assert len(set(urls)) == len(PAGES)
    for index, url in enumerate(urls):
        assert f':has(input[value="{index}"]) {{ --nav-icon: url("{url}"); }}' in style


def test_wheel_manifest_includes_every_runtime_asset():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assets = project["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    for filename in ("tokens.css", "dashboard.css", "fonts.css", "fonts", "brand-mark.svg"):
        source = f"design-system/{filename}"
        assert Path(source).exists()
        assert assets[source] == f"bc02/dashboard/design_system/{filename}"
