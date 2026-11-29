"""The dashboard uses the same locally packaged design assets in every environment."""

import re
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from bc02.dashboard import icons, theme
from bc02.dashboard.app import DISCOURSE_PAGE, NAV_GROUPS, PAGE_SECTIONS, PAGES, WORKSPACE_PAGES
from bc02.dashboard.charts import series_colors
from bc02.dashboard.profile import PROFILE_PAGE
from bc02.dashboard.workspace import SECTIONS, TREND_PAGE


def test_styles_embed_local_fonts_and_resolve_every_custom_property(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    styles = theme.design_styles()
    assert "data:font/woff2;base64," in styles
    assert "https://" not in re.sub(r"/\*.*?\*/", "", styles, flags=re.S)
    assert "url(fonts/" not in styles
    # st.html sanitizes its body; any tag-like text inside the CSS drops the whole stylesheet.
    assert not re.search(r"<[A-Za-z/!]", styles.removeprefix("<style>").removesuffix("</style>"))
    definitions = set(re.findall(r"(--[\w-]+)\s*:", styles))
    references = set(re.findall(r"var\((--[\w-]+)", styles))
    assert references <= definitions
    rendered = []
    monkeypatch.setattr(theme.st, "html", rendered.append)
    monkeypatch.setattr(theme.st, "session_state", {})
    theme.apply_theme()
    assert rendered[0].startswith(styles)
    assert ":root .stApp" in rendered[0].removeprefix(styles)
    assert rendered[0].endswith("{ color-scheme: light; }</style>")


@pytest.mark.parametrize(("mode", "prefix"), [("light", ""), ("dark", "dark-")])
def test_native_streamlit_palette_matches_the_shared_tokens(mode, prefix):
    settings = tomllib.loads(Path(".streamlit/config.toml").read_text(encoding="utf-8"))["theme"]
    for setting, token in {
        "primaryColor": "primary",
        "backgroundColor": "surface",
        "secondaryBackgroundColor": "primary-soft",
        "textColor": "text",
    }.items():
        assert settings[mode][setting] == theme.design_color(f"{prefix}{token}")
    chart_colors = settings[mode]["chartCategoricalColors"]
    assert chart_colors == [theme.design_color(f"{prefix}chart-{slot}") for slot in range(1, 8)]
    assert len(set(chart_colors)) == 7
    with pytest.raises(ValueError, match="Unknown design color"):
        theme.design_color("missing")


def test_chart_palette_follows_workspace_theme(monkeypatch):
    session = {}
    monkeypatch.setattr(theme.st, "session_state", session)
    monkeypatch.setattr(theme.st, "context", SimpleNamespace(theme=SimpleNamespace(type="dark")))
    for mode, prefix in ((None, ""), ("dark", "dark-"), ("light", ""), ("auto", "dark-")):
        session["workspace_theme"] = mode
        assert series_colors()[0] == theme.design_color(f"{prefix}chart-1")


@pytest.mark.parametrize("prefix", ["", "dark-"])
def test_workspace_text_and_focus_meet_contrast_targets(prefix):
    def luminance(token):
        color = theme.design_color(f"{prefix}{token}")
        channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))

    pairs = [
        ("text", "background", 4.5),
        ("text-muted", "background", 4.5),
        ("text-muted", "surface", 4.5),
        ("primary", "primary-soft", 4.5),
        ("primary-foreground", "primary", 4.5),
        ("primary-foreground", "primary-hover", 4.5),
        ("focus", "background", 3),
        ("focus", "surface", 3),
        ("control-border", "surface", 3),
        *((state, f"{state}-soft", 4.5) for state in ("success", "warning", "error", "info")),
    ]
    for foreground, background, minimum in pairs:
        low, high = sorted((luminance(foreground), luminance(background)))
        assert (high + 0.05) / (low + 0.05) >= minimum, (prefix, foreground, background)


def test_sidebar_groups_label_the_first_section_in_each_group(monkeypatch):
    rendered = []
    monkeypatch.setattr(icons.st, "html", rendered.append)
    icons.render_navigation_groups(NAV_GROUPS)
    (style,) = rendered
    assert sum(size for _, size in NAV_GROUPS) == sum(map(len, PAGE_SECTIONS.values()))
    start = 1
    for label, size in NAV_GROUPS:
        option = f'[role="radiogroup"] > div:nth-child({start})'
        assert f'{option}::before {{ content: "{label}"; }}' in style
        start += size


def test_sidebar_navigation_lists_each_page_once():
    pages = [page for entries in PAGE_SECTIONS.values() for page in entries]
    assert sorted(pages) == sorted([*PAGES, *WORKSPACE_PAGES, DISCOURSE_PAGE])
    workspace = [top for tops in SECTIONS.values() for top in tops]
    assert len(workspace) == len(set(workspace))
    views = [view for tops in SECTIONS.values() for leaves in tops.values() for view in leaves]
    assert sorted(views) == sorted([*pages, TREND_PAGE])
    assert (set(pages) - {PROFILE_PAGE}) | {"Của tôi", "Tôi", "Trợ lý"} == icons.ICON_PATHS.keys()
    workspace_markup = Path("design-system/artifact-workspace.html").read_text(encoding="utf-8")
    assert 'data-route="ho-so"' not in workspace_markup
    routes = re.findall(r'<a[^>]*data-route="([^"]+)"', workspace_markup)
    assert routes[routes.index("bao-cao") + 1] == "cua-toi"
    assert icons.ICON_PATHS["Tôi"] == icons.ICON_PATHS["Của tôi"]


def test_wheel_manifest_includes_every_runtime_asset():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assets = project["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    assets_used = ("tokens.css", "dashboard.css", "fonts.css", "fonts", "brand-mark.svg")
    assets_used += (
        "logo.svg",
        "assistant-mark.svg",
        "artifact-workspace.html",
        "artifact-workspace.css",
        "artifact-workspace.js",
        "landing.html",
        "entry-media",
    )
    for filename in assets_used:
        source = f"design-system/{filename}"
        assert Path(source).exists()
        assert assets[source] == f"bc02/dashboard/design_system/{filename}"


def test_landing_embeds_packaged_webp_illustrations():
    from bc02.dashboard.entry import landing_markup

    html = landing_markup()
    assert 'src="entry-media/' not in html
    image_sources = re.findall(r'src="(data:image/webp;base64,[^"]+)"', html)
    assert len(image_sources) == 14
    assert len(set(image_sources)) == 8


def test_brand_mark_is_inlined_without_fixed_size():
    from bc02.dashboard.theme import brand_mark

    svg = brand_mark()
    assert svg.startswith("<svg") and 'width="64"' not in svg
    assert 'aria-hidden="true"' in svg and "var(--logo-ink" in svg
