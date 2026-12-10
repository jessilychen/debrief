"""The "Carolina" look: sky blue + navy, Outfit font, quiet hover effects.

Colors and the font live in .streamlit/config.toml. This file adds the few
things config.toml can't do: hover effects, the step tracker, and the small
usage list in the sidebar.
"""

import streamlit as st

SKY = "#4B9CD3"        # accent (buttons, active menu item, progress)
SKY_TEXT = "#2A6A9E"   # darker sky blue for small text, so it's easy to read
NAVY = "#13294B"       # main text + sidebar
INK_ON_SKY = "#0B1E38" # text on top of sky blue
BORDER = "#DCE6F1"
TINT = "#E8F2FA"
MUTED = "#4A5B78"

EASE = "cubic-bezier(.2,.7,.2,1)"

CSS = f"""
<style>
/* One soft fade when a page first opens. Nothing else moves on its own. */
@keyframes debrief-in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
[data-testid="stMainBlockContainer"] {{ animation: debrief-in .5s {EASE} both; }}

/* Buttons: navy text on sky blue (easier to read than white), soft glow on hover. */
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"],
.stFormSubmitButton button[kind="primaryFormSubmit"] {{ color: {INK_ON_SKY}; font-weight: 500; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {{
  transition: box-shadow .25s, background-color .2s, border-color .2s, filter .2s;
}}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover, .stLinkButton a:hover {{
  box-shadow: 0 6px 16px -10px {SKY};
}}
.stButton button[kind="primary"]:hover, .stDownloadButton button[kind="primary"]:hover {{
  filter: brightness(1.06); color: {INK_ON_SKY};
}}

/* Cards (bordered boxes): border turns sky blue and lifts 1px on hover. */
[class*="st-key-card_"] {{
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

/* Tabs: selected tab label in navy (sky blue text is too light to read). */
.stTabs [aria-selected="true"] p {{ color: {NAVY}; font-weight: 600; }}

/* Sidebar menu: soft tint on hover, sky blue fill for the page you're on. */
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{
  border-radius: 10px; min-height: 44px; padding: 0 10px; transition: background-color .2s, color .2s;
}}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.08); }}
.st-key-nav_on [data-testid="stPageLink-NavLink"], .st-key-nav_on [data-testid="stPageLink-NavLink"]:hover {{ background: {SKY} !important; }}
.st-key-nav_on [data-testid="stPageLink-NavLink"] * {{ color: {INK_ON_SKY} !important; }}
[data-testid="stSidebar"] [class*="st-key-nav_"] {{ margin-bottom: -12px; }}

/* Less empty space above the page title. */
[data-testid="stMainBlockContainer"] {{ padding-top: 3rem; }}
.debrief-usage {{ margin-bottom: 6px; }}

.debrief-brand {{ font: 700 22px Outfit, sans-serif; color: #FFFFFF; padding: 4px 10px 10px; }}
.debrief-usage {{ display: flex; flex-direction: column; gap: 7px; font-size: 13px; color: #C9D6E8; padding: 0 10px; }}
.debrief-usage div {{ display: flex; justify-content: space-between; gap: 12px; }}
.debrief-usage b {{ color: #FFFFFF; font-weight: 600; font-variant-numeric: tabular-nums; }}

/* Page header + step tracker */
.debrief-eyebrow {{ font-size: 12px; letter-spacing: 2px; text-transform: uppercase; color: {SKY_TEXT}; margin-bottom: -8px; }}
.debrief-steps {{ display: flex; align-items: center; gap: 10px; margin: 2px 0 18px; }}
.debrief-step {{ display: flex; align-items: center; gap: 10px; flex: 1 1 auto; min-width: 0; font-size: 13px; color: {MUTED}; }}
.debrief-step:last-child {{ flex: 0 1 auto; }}
.debrief-step .dot {{ width: 20px; height: 20px; flex: none; border-radius: 50%; box-sizing: border-box; display: grid;
  place-items: center; font-size: 11px; font-weight: 700; border: 1.5px solid {BORDER}; }}
.debrief-step.done {{ color: {NAVY}; }}
.debrief-step.done .dot {{ background: {SKY}; border-color: {SKY}; color: {INK_ON_SKY}; }}
.debrief-step.now {{ color: {NAVY}; font-weight: 600; }}
.debrief-step.now .dot {{ border: 2px solid {SKY}; }}
.debrief-step.now .dot::after {{ content: ""; width: 8px; height: 8px; border-radius: 50%; background: {SKY}; }}
.debrief-step .line {{ flex: 1; height: 2px; background: {BORDER}; }}
.debrief-step.done .line {{ background: {SKY}; }}
.debrief-step span.name {{ white-space: nowrap; }}

@media (max-width: 640px) {{ .debrief-step span.name {{ display: none; }} .debrief-step.now span.name {{ display: inline; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""

STEP_NAMES = ["Notes", "Confirm", "Contacts", "Drafts"]


def apply():
    """Add the CSS to the page. Call once per run."""
    st.markdown(CSS, unsafe_allow_html=True)


def eyebrow(text):
    """Small uppercase label above a page title."""
    st.markdown(f'<div class="debrief-eyebrow">{text}</div>', unsafe_allow_html=True)


def steps(current):
    """Step tracker: Notes > Confirm > Contacts > Drafts. current = 0..3."""
    parts = []
    for i, name in enumerate(STEP_NAMES):
        state = "done" if i < current else ("now" if i == current else "")
        dot = "✓" if i < current else ""
        line = '<span class="line"></span>' if i < len(STEP_NAMES) - 1 else ""
        parts.append(f'<div class="debrief-step {state}"><span class="dot">{dot}</span>'
                     f'<span class="name">{name}</span>{line}</div>')
    st.markdown(f'<div class="debrief-steps" aria-label="Step {current + 1} of 4">{"".join(parts)}</div>',
                unsafe_allow_html=True)


def brand():
    st.markdown('<div class="debrief-brand">Debrief</div>', unsafe_allow_html=True)


def usage(rows):
    """Compact list of usage numbers for the sidebar. rows = [(label, number), ...]"""
    inner = "".join(f"<div><span>{label}</span><b>{value}</b></div>" for label, value in rows)
    st.markdown(f'<div class="debrief-usage">{inner}</div>', unsafe_allow_html=True)
