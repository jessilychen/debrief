"""The look: navy + sky blue on white, Roboto font, quiet hover effects.

Colors and the font live in .streamlit/config.toml. This file adds the few
things config.toml can't do: hover effects, the thin sky-blue stripe at the
top, and the step tracker.
"""

import html

import streamlit as st

NAVY = "#13294B"       # buttons, sidebar, strong text
SKY = "#4B9CD3"        # accent: top stripe, active menu item, hover borders
INK_ON_SKY = "#0B1E38" # text on top of sky blue
INK = "#222222"        # body text (near black, like the reference site)
LINK = "#2B6CB0"       # links: blue and underlined
BORDER = "#DADDE1"     # light gray card borders
MUTED = "#5F6670"

EASE = "cubic-bezier(.2,.7,.2,1)"

CSS = f"""
<style>
/* Thin sky-blue stripe across the very top of the page. */
[data-testid="stApp"]::before {{ content: ""; position: fixed; top: 0; left: 0; right: 0; height: 6px;
  background: {SKY}; z-index: 999999; }}

/* One soft fade when a page first opens. Nothing else moves on its own. */
@keyframes debrief-in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
[data-testid="stMainBlockContainer"] {{ animation: debrief-in .5s {EASE} both; padding-top: 3rem; }}

/* Headings: near black, medium weight. */
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4 {{
  color: {INK}; font-weight: 500; letter-spacing: -0.2px; }}

/* Links in the page: blue and underlined. */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] a {{ color: {LINK}; text-decoration: underline;
  text-underline-offset: 2px; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] a:hover {{ color: {NAVY}; }}

/* Buttons: soft shadow on hover. */
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {{
  transition: box-shadow .25s, background-color .2s, border-color .2s; font-weight: 500;
}}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover, .stLinkButton a:hover {{
  box-shadow: 0 6px 16px -10px {NAVY};
}}

/* Cards (bordered boxes): white with a light gray border; turns sky blue on hover. */
[class*="st-key-card_"] {{ background: #FFFFFF; border-color: {BORDER} !important;
  transition: border-color .25s, box-shadow .25s, transform .25s {EASE};
}}
[class*="st-key-card_"]:hover {{
  border-color: {SKY} !important; box-shadow: 0 10px 24px -18px rgba(19,41,75,.45); transform: translateY(-1px);
}}

/* Copy boxes: always show the copy button (not just on hover), so it's easy to find on a phone. */
[data-testid="stCode"] div:has([data-testid="stElementToolbarButton"]),
[data-testid="stCode"] [data-testid="stElementToolbarButton"], [data-testid="stCode"] [data-testid="stElementToolbarButton"] * {{ opacity: 1 !important; visibility: visible !important; }}
[data-testid="stCode"] pre {{ border: 1px solid {BORDER}; padding-right: 52px; transition: border-color .2s; }}
[data-testid="stCode"]:hover pre {{ border-color: {SKY}; }}

/* Tabs: selected tab label in navy. */
.stTabs [aria-selected="true"] p {{ color: {NAVY}; font-weight: 500; }}

/* Sidebar menu: navy background, white spaced-out text, sky blue fill for the page you're on. */
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{
  border-radius: 8px; min-height: 44px; padding: 0 10px; transition: background-color .2s, color .2s;
}}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {{ font-size: 15px; letter-spacing: 0.6px; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.08); }}
.st-key-nav_on [data-testid="stPageLink-NavLink"], .st-key-nav_on [data-testid="stPageLink-NavLink"]:hover {{ background: {SKY} !important; }}
.st-key-nav_on [data-testid="stPageLink-NavLink"] * {{ color: {INK_ON_SKY} !important; }}
[data-testid="stSidebar"] [class*="st-key-nav_"] {{ margin-bottom: -12px; }}

.debrief-brand {{ font: 500 24px Roboto, sans-serif; letter-spacing: 0.4px; color: #FFFFFF; padding: 4px 10px 10px; }}

/* Page header + step tracker (circles like page numbers). */
.debrief-eyebrow {{ font-size: 12px; letter-spacing: 2px; text-transform: uppercase; color: {LINK}; margin-bottom: -8px; }}
.debrief-steps {{ display: flex; align-items: center; gap: 10px; margin: 2px 0 18px; }}
.debrief-step {{ display: flex; align-items: center; gap: 10px; flex: 1 1 auto; min-width: 0; font-size: 14px; color: {MUTED}; }}
.debrief-step:last-child {{ flex: 0 1 auto; }}
.debrief-step .dot {{ width: 24px; height: 24px; flex: none; border-radius: 50%; box-sizing: border-box; display: grid;
  place-items: center; font-size: 12px; font-weight: 500; border: 1.5px solid {BORDER}; color: {MUTED}; }}
.debrief-step.done {{ color: {INK}; }}
.debrief-step.done .dot {{ background: {NAVY}; border-color: {NAVY}; color: #FFFFFF; }}
.debrief-step.now {{ color: {INK}; font-weight: 500; }}
.debrief-step.now .dot {{ border: 1.5px solid {INK}; color: {INK}; }}
.debrief-step .line {{ flex: 1; height: 1px; background: {BORDER}; }}
.debrief-step.done .line {{ background: {NAVY}; }}
.debrief-step span.name {{ white-space: nowrap; }}

/* Notes questions: the one you're on gets a navy "spotlight" card. */
.st-key-spotlight {{ border: 2px solid {NAVY} !important; border-radius: 12px; padding: 20px 24px 16px;
  box-shadow: 0 12px 32px -20px rgba(19,41,75,.5); margin: 4px 0; }}
.debrief-qcount {{ font-size: 12px; letter-spacing: 2px; text-transform: uppercase; color: {LINK}; margin-bottom: -10px; }}
.debrief-q {{ display: flex; align-items: center; gap: 14px; font-size: 16px; color: {MUTED}; padding: 6px 2px; }}
.debrief-q .dot {{ width: 26px; height: 26px; flex: none; border-radius: 50%; box-sizing: border-box; display: grid;
  place-items: center; font-size: 13px; font-weight: 500; border: 1.5px dashed #B5BAC2; color: {MUTED}; }}
.debrief-q.done .dot {{ background: {NAVY}; border: 0; color: #FFFFFF; }}
.debrief-q b {{ font-weight: 500; color: {INK}; }}
.debrief-q.later b {{ color: {MUTED}; font-weight: 400; }}
[class*="st-key-qdone_"] {{ margin-bottom: -10px; }}
[class*="st-key-qdone_"] [data-testid="stHorizontalBlock"] {{ gap: 8px; flex-wrap: nowrap; align-items: center; }}
[class*="st-key-qdone_"] [data-testid="stColumn"] {{ min-width: 0 !important; width: auto !important; flex: 1 1 auto; }}
[class*="st-key-qdone_"] [data-testid="stColumn"]:last-child {{ flex: 0 0 auto; }}
[class*="st-key-qdone_"] [data-testid="stColumn"]:last-child [data-testid="stVerticalBlock"] {{ align-items: flex-end; }}

/* Small text buttons (Edit, sample data, add another way): blue and underlined, like links. */
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"] p {{ color: {LINK}; text-decoration: underline;
  text-underline-offset: 2px; font-weight: 400; }}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"]:hover p {{ color: {NAVY}; }}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"]:hover {{ box-shadow: none; }}

/* Choice tiles: big buttons with a title and one line of description. */
[class*="st-key-tile_"] button, [class*="st-key-tileon_"] button {{ min-height: 132px; justify-content: flex-start;
  align-items: flex-start; text-align: left; padding: 20px; border-radius: 12px; background: #FFFFFF;
  border: 1px solid {BORDER}; transition: border-color .2s, box-shadow .25s, transform .25s {EASE}; }}
[class*="st-key-tile_"] button span[data-has-shortcut], [class*="st-key-tileon_"] button span[data-has-shortcut] {{
  display: flex; flex-direction: column; align-items: flex-start; gap: 10px; }}
[class*="st-key-tile_"] button p, [class*="st-key-tileon_"] button p {{ font-size: 15px; font-weight: 400; color: {MUTED}; line-height: 1.45; text-align: left; }}
[class*="st-key-tile_"] button strong, [class*="st-key-tileon_"] button strong {{ font-size: 18px; font-weight: 500; color: {INK}; }}
[class*="st-key-tile_"] button [data-testid="stIconMaterial"], [class*="st-key-tileon_"] button [data-testid="stIconMaterial"] {{ font-size: 28px; color: {LINK}; }}
[class*="st-key-tile_"] button:hover {{ border-color: {SKY}; transform: translateY(-1px); }}
[class*="st-key-tileon_"] button {{ border: 2px solid {NAVY}; }}
[class*="st-key-tileon_"] button [data-testid="stIconMaterial"] {{ color: {NAVY}; }}

@media (max-width: 640px) {{ .debrief-step span.name {{ display: none; }} .debrief-step.now span.name {{ display: inline; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""

STEP_NAMES = ["Add notes", "Match names", "Review people", "Copy follow-ups"]


def apply():
    """Add the CSS to the page. Call once per run."""
    st.markdown(CSS, unsafe_allow_html=True)


def eyebrow(text):
    """Small uppercase label above a page title."""
    st.markdown(f'<div class="debrief-eyebrow">{text}</div>', unsafe_allow_html=True)


def steps(current):
    """Step tracker: Add notes > Match names > Review people > Copy follow-ups. current = 0..3.

    Finished steps get a filled navy circle with a check; the current step is an
    outlined circle with its number, like the page numbers on the reference site.
    """
    parts = []
    for i, name in enumerate(STEP_NAMES):
        state = "done" if i < current else ("now" if i == current else "")
        dot = "✓" if i < current else str(i + 1)
        line = '<span class="line"></span>' if i < len(STEP_NAMES) - 1 else ""
        parts.append(f'<div class="debrief-step {state}"><span class="dot">{dot}</span>'
                     f'<span class="name">{name}</span>{line}</div>')
    st.markdown(f'<div class="debrief-steps" aria-label="Step {current + 1} of 4">{"".join(parts)}</div>',
                unsafe_allow_html=True)


def brand():
    st.markdown('<div class="debrief-brand">Debrief</div>', unsafe_allow_html=True)


def question_line(state, number, name, detail):
    """One folded-up question line. state = "done" (check mark) or "later" (faded)."""
    dot = "✓" if state == "done" else str(number + 1)
    extra = f" · {html.escape(detail)}" if detail else ""
    return (f'<div class="debrief-q {state}"><span class="dot">{dot}</span>'
            f'<span><b>{name}</b>{extra}</span></div>')
