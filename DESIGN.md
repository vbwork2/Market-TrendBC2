---
version: alpha
name: "demo.edufun.ai-inspired"
description: "A design system measured from demo.edufun.ai on 2026-11-06. Inspired by it, not affiliated with it."
colors:
  background: "#f5efe0"
  text: "#35426e"
  surface-inverse: "#35426e"
  text-inverse: "#f5efe0"
  primary: "#35426e"
  primary-foreground: "#f5efe0"
  heading: "#35426e"
  surface: "#f5efe0"
  border: "#35426e"
  text-muted: "#35426e"
  accent: "#c83538"
  focus: "#c83538"
typography:
  h1:
    fontFamily: "\"Bricolage Grotesque\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 1.65
    letterSpacing: -0.02em
  body-lg:
    fontFamily: "\"Inter Tight\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.65
  h2:
    fontFamily: "\"Bricolage Grotesque\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 24px
    fontWeight: 800
    lineHeight: 1.333333
    letterSpacing: -0.02em
  body:
    fontFamily: "\"Inter Tight\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.65
  overline:
    fontFamily: "\"Inter Tight\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 1.5
    letterSpacing: 0.08em
  label:
    fontFamily: "\"Inter Tight\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 14px
    fontWeight: 700
    lineHeight: 1.65
  button:
    fontFamily: "\"Inter Tight\", ui-sans-serif, system-ui, sans-serif"
    fontSize: 15px
    fontWeight: 700
    lineHeight: 1.65
rounded:
  sm: 4px
  none: 0px
spacing:
  "1": 4px
  "2": 8px
  "3": 12px
  "4": 16px
  "5": 20px
  "6": 24px
  "8": 32px
  "12": 48px
  "16": 64px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    typography: "{typography.button}"
    rounded: "{rounded.none}"
    padding: "12px 24px"
    height: 51px
  input:
    backgroundColor: transparent
    textColor: "{colors.text}"
    typography: "{typography.button}"
    rounded: "{rounded.none}"
    padding: "10px 12px"
    height: 47px
  band-inverse:
    backgroundColor: "{colors.surface-inverse}"
    textColor: "{colors.text-inverse}"
  page:
    backgroundColor: "{colors.background}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
  navigation:
    backgroundColor: transparent
    height: 60px
---

# BC02 editorial design system

Inspired by [demo.edufun.ai](https://demo.edufun.ai), not affiliated with it.
Reviewed on 06/11/2026 in Asia/Bangkok at 1440px and 390px. The home,
leaderboard and cohort routes all redirect to the same public sign-in screen.
Six visits describe viewport and color-scheme variations of that screen, not six
independent pages. No account, authenticated dashboard or private data was accessed.

## Overview

Use an ivory page with navy type and distinct rounded sections. The heading is
Bricolage Grotesque at weight 800; interface text is Inter Tight. The signature is
a printed-journal rhythm with compact uppercase labels, strong headings and
fine rules. The sidebar pairs an original BC02 logo with the
“Market Trends” title. The mark uses ascending ivory bars on the red accent.

## Colors

- `{colors.background}` / `{colors.surface}` = `#f5efe0`: page, sidebar and fields.
- `{colors.text}` / `{colors.heading}` / `{colors.border}` = `#35426e`: navy ink,
  body copy, headings, rules and primary buttons. Ink on ivory has 8.49:1 contrast.
- `{colors.primary-foreground}` / `{colors.text-inverse}` = `#f5efe0`: text on navy.
- `{colors.accent}` / `{colors.focus}` = `#c83538`: sidebar logo, short section labels,
  active-tab underline and focus. Red on ivory has 4.55:1 contrast.
- `{colors.text-muted}` stays navy; preserve readable contrast for metadata.
- `dashboard.css` derives a 5% ink wash and a 24% ink border tint for dense panels.
  These are BC02 adaptations, not separately measured source colors.
- Dark mode uses a deep navy background, pale text, lavender metric
  cards and a light coral accent. Its tokens live in `tokens.css`. Dashboard
  recipes follow Streamlit's active color scheme, including the system setting.

The source exposes a gold accent `#d2ae6d` in its stylesheet, but it was not visible
in the inspected screen; it is not promoted into the working palette. No chart
palette was measured. Single-series bars use the primary token of each mode.
Multi-series charts use `--color-chart-1..7` (light) and `--color-dark-chart-1..7`
(dark) in fixed order, validated for lightness, chroma and colour-vision separation
on each surface. Light slots 2-5 sit below 3:1 on ivory, so every multi-series
chart keeps a table view. `charts.py` draws Altair charts from these tokens.
- The sidebar is a navy band in both modes (`--color-surface-inverse`, dark
  `--color-dark-sidebar`) with ivory text; it holds only the logo and navigation.

## Typography

- `{typography.h1}`: 32px, Bricolage Grotesque 800, line-height 1.65,
  tracking -0.02em, as measured on the sign-in heading.
- `{typography.body}` / `{typography.body-lg}`: 16px, Inter Tight 400,
  line-height 1.65, sentence case. The initial heuristic incorrectly treated
  uppercase navigation as body text; the visible paragraph is the reference.
- `{typography.overline}`: 13px/600, line-height 1.5, tracking 0.08em, uppercase.
- `{typography.label}`: 14px/700 for form labels, as measured.
- `{typography.button}`: 15px/700, line-height 1.65, as measured on the main button.
- `{typography.h2}`: 24px/800 is a BC02 adaptation using the source stylesheet's
  24px size step; it was not a rendered secondary heading on the sign-in screen.
  The initial mobile h2=32px guess was the main heading misclassified, not evidence
  of a responsive type change.

Both fonts are free under the SIL Open Font License. Local WOFF2 subsets cover
Latin, extended Latin and Vietnamese. Font files, source URLs and licenses live
in `design-system/fonts/`. Runtime CSS embeds them; browsers make no font requests.
Use the same font sizes on phone and desktop. Use tabular numerals for metrics.

## Layout

Use a 4px grid: 4, 8, 12, 16, 20, 24 and 64px were measured. BC02 adds 32 and 48px
as grid multiples for workspace gutters and sections. The measured desktop
container is 1392px. Align headings, rules, tables and form edges to one content
axis. Keep the operational sidebar; the source's centered sign-in layout is not
a suitable replacement for dashboard navigation. Use 16px phone gutters.

## Elevation & Depth

The reference has no measured box shadows. Keep dashboard cards and fields flat;
separate content with navy rules and a subtle ink wash. Do not introduce floating
white cards, glossy gradients or decorative shadows.

## Shapes

The measured button and text input are square. The demo adapts the reference
with 16px panels and native fields, plus 10px buttons and navigation rows.
Use 1px borders and retain a 2px accent rule where needed.

## Components

Primary buttons use navy fill and ivory text, with a 1px navy border, rounded
corners and a 51px minimum height. The source's 159px horizontal button padding
comes from a fixed-width login form. BC02 uses 24px horizontal padding so labels
fit reusable actions; this is an explicit adaptation.

Inputs use an ivory fill, a tinted navy border and a 47px minimum height. Preserve their
labels and visible red focus outline. Navigation rows retain native radio inputs
for keyboard use; the selected row has an ivory fill, navy text and a red left rule
on the navy sidebar. The 232px sidebar uses 34px rows in three labelled groups and
shows only the logo and navigation; filters and inputs stay on the page.
Each page has one title (its navigation name) and a one-line caption.
Place page titles and section headings on the page background. Put each section's
content in a separate rounded panel with a subtle ink wash and inner padding.
Use navy metric cards with ivory labels and bold 36px tabular numerals.

Tổng quan kỳ shows highlighted stories as compact story cards (BC02 adaptation, not
measured) in a three-column grid per scope; columns stack on phones. Each card is an
ivory surface with a 2px navy top rule (red when the story needs review), a rank and
dimension overline, a 16px display title clamped to two lines (`--card-title-lines`),
a 14px summary clamped to three lines (`--card-summary-lines`), metadata and a score
chip. A Nguồn link and a Chi tiết popover hold the source and full verification data.
Three 36px rating buttons (`--button-height-compact`) with icons and visible labels
record feedback; the saved choice turns primary and a caption confirms it. Danh sách
tin keeps the full story view.

The Hỏi đáp page follows a chat layout (BC02 adaptation, not measured). A 760px
centred thread (`--chat-width`) holds flat assistant answers with the accent avatar
and right-aligned question bubbles on the ink wash. The composer is a pill
(`--radius-composer`) pinned to the bottom. Starter questions show only before the
first message. The conversation picker, user name, index and memory sit in one
icon-only options popover aligned right above the thread, closed until clicked, and
the AI notice is a single centred caption under the thread.

Each page's title and caption stay pinned under the 60px Streamlit toolbar
(`--toolbar-height`) while content scrolls, on the page background with a fine rule.

## Do's and Don'ts

### Do

- Read the provenance before describing which parts were measured.
- Use CSS tokens for all new colors, fonts, sizes and radii.
- Keep dashboard article summaries in sentence case with source links.
- Preserve the existing two scopes, publish gate, navigation and real-data behavior.
- Use meaningful labels and keyboard focus for every interactive control.

### Don't

- Do not reuse the source's brand assets, copy, logo or texture image.
- Do not imitate the source's stamp artwork.
- Do not turn body paragraphs into uppercase captions.
- Do not present unpublished summaries or fixture records as real reports.

## Motion

No transitions were measured. Controls respond immediately. The Giới thiệu page
uses a short, staggered entrance for feature cards, with motion disabled when the
system requests reduced motion.

Loading uses one BC02 adaptation, not measured: a 1200ms pulse cycle
(`--motion-loading`). Every Streamlit spinner label gets trailing dots that grow in
steps. In the Hỏi đáp page the pending answer shows three pulsing accent dots
(`.loading-dots`) beside the current stage, then the verified answer is typed word
by word. Both effects are static when the system requests reduced motion.

## Iconography & Graphics

No inline SVG icons, imagery, videos or canvases were measured. Giới thiệu and the
sidebar use local line icons beside visible labels. The sidebar icons inherit the
label color for selected and unselected states. The icons are decorative.
Reference screenshots are retained locally only for comparison.

## Responsive Behavior

The public sign-in screen retains its type scale at 390px. BC02 keeps Streamlit's
sidebar behavior and stacks its existing content on narrow screens. The 760px
workspace gutter breakpoint is a BC02 adaptation, not a measured source breakpoint.
Primary actions retain a usable minimum height; long Vietnamese headings wrap.

## Known Gaps

The authenticated site, cohort contents, actual leaderboard and cards behind
sign-in were unavailable. All three tested routes showed the same sign-in page.
A dark-mode preference produced the same ivory screen; no dark theme was extracted.
The source's paper grain is visible but deliberately not copied. No product data
or business logic can be inferred from this design measurement.

## Files

- `design-system/roles.json`: reviewed roles; regenerate tokens from this file.
- `design-system/tokens.css`: shared CSS variables, loaded globally by Streamlit.
- `design-system/theme.css`: Tailwind v4 equivalent for future consumers.
- `design-system/design.tokens.json`: W3C tokens.
- `design-system/dashboard.css`: BC02 component recipes and documented adaptations.
- `design-system/brand-mark.svg`: the sidebar logo, using the accent and inverse text colors.
- `design-system/fonts.css`, `fonts/`: local licensed fonts.
- `design-system/preview.html`: token and component catalog.
- `design-system/comparison.html`: public source and real BC02 screenshots side by side.
- `design-system/source/`: local measurements and visual QA, excluded from Git/Docker.

The wheel bundles runtime styles, fonts and the logo using Hatch force-include.
The Docker build copies these assets before building the wheel. CSS does not depend on the
process working directory. Streamlit's light and dark palettes and chart series
colors are mirrored in `.streamlit/config.toml` and checked against the tokens
by offline tests.
