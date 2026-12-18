"""The look: the same dark "glass" style as the landing page (landing/voice.html).

Dark navy page with soft sky-blue glows, see-through glass cards, sky-blue
buttons with navy text, Space Grotesk headings and Inter for everything else.
The colors and fonts live in .streamlit/config.toml. This file adds what
config.toml can't do: the glows, glass cards, hover effects and the step tracker.
"""

import html

import streamlit as st

BG = "#0B1626"          # page
SKY = "#4B9CD3"         # accent: buttons, active menu item, numbers
SKY_LIGHT = "#8CC4EC"   # links and small labels
SOFT = "#C9D6E6"        # secondary text
DIM = "#A9B8CA"         # quiet text
LINE = "rgba(255,255,255,.16)"
GLASS = "rgba(255,255,255,.07)"

EASE = "cubic-bezier(.2,.8,.2,1)"

CSS = f"""
<style>
/* Soft sky-blue glows behind everything, like the landing page. */
[data-testid="stApp"] {{ background:
  radial-gradient(620px 620px at 92% 8%, rgba(75,156,211,.20), transparent 70%),
  radial-gradient(520px 520px at 0% 85%, rgba(75,156,211,.12), transparent 70%), {BG};
  background-attachment: fixed; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* One soft fade-up when a page first opens. Nothing else moves on its own. */
@keyframes debrief-in {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
[data-testid="stMainBlockContainer"] {{ animation: debrief-in .7s {EASE} both; padding-top: 3rem; }}

/* Headings: Space Grotesk, tight letter spacing. */
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4 {{
  font-family: "Space Grotesk", sans-serif; letter-spacing: -0.03em; color: #FFFFFF; }}
[data-testid="stMain"] h1 {{ font-size: clamp(34px, 4vw, 46px); line-height: 1.05; }}
[data-testid="stCaptionContainer"], [data-testid="stMain"] small {{ color: {DIM}; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p {{ color: {SOFT}; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] strong {{ color: #FFFFFF; }}

/* Main buttons: sky blue, navy text, glow. Other buttons: see-through with a thin border. */
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {{
  font-weight: 600; transition: transform .25s ease, box-shadow .25s ease, background-color .25s, border-color .25s; }}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"]:focus {{
  background: {SKY}; border-color: {SKY}; color: {BG}; box-shadow: 0 10px 30px rgba(75,156,211,.35); }}
[data-testid="stBaseButton-primary"] p, [data-testid="stMain"] [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p {{ color: {BG}; }}
[data-testid="stBaseButton-primary"]:hover {{ background: {SKY}; border-color: {SKY}; color: {BG};
  transform: translateY(-2px); box-shadow: 0 16px 40px rgba(75,156,211,.5); }}
[data-testid="stBaseButton-secondary"], .stLinkButton a {{ background: transparent; border: 1px solid rgba(255,255,255,.25); color: #FFFFFF; }}
[data-testid="stBaseButton-secondary"]:hover, .stLinkButton a:hover {{ background: rgba(255,255,255,.07);
  border-color: rgba(255,255,255,.4); color: #FFFFFF; transform: translateY(-2px); }}

/* Small text buttons (Edit, sample data, add another way): light sky, like links. */
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"] p {{ color: {SKY_LIGHT}; font-weight: 500; }}
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"]:hover p {{ color: #FFFFFF; }}

/* Glass cards (bordered boxes): see-through, blurred, lift on hover. */
[class*="st-key-card_"], .st-key-spotlight, [data-testid="stExpander"] details {{
  background: {GLASS}; border: 1px solid {LINE} !important; border-radius: 20px;
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); box-shadow: 0 12px 40px rgba(0,0,0,.28); }}
[class*="st-key-card_"] {{ transition: transform .3s ease, box-shadow .3s ease, border-color .3s ease; }}
[class*="st-key-card_"]:hover {{ transform: translateY(-4px); box-shadow: 0 22px 50px rgba(0,0,0,.4); border-color: rgba(255,255,255,.3) !important; }}

/* Text boxes: darker glass. */
[data-testid="stTextInputRootElement"], [data-testid="stTextArea"] textarea, [data-baseweb="select"] > div {{
  background: rgba(255,255,255,.05); }}

/* Copy boxes: always show the copy button (not just on hover), so it's easy to find on a phone. */
[data-testid="stCode"] div:has([data-testid="stElementToolbarButton"]),
[data-testid="stCode"] [data-testid="stElementToolbarButton"], [data-testid="stCode"] [data-testid="stElementToolbarButton"] * {{ opacity: 1 !important; visibility: visible !important; }}
[data-testid="stCode"] pre {{ background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.12); border-radius: 12px;
  padding-right: 52px; color: #E3EAF3; transition: border-color .2s; }}
[data-testid="stCode"]:hover pre {{ border-color: rgba(255,255,255,.3); }}

/* Warnings (unverified emails): the landing page's soft yellow. */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {{
  background: rgba(242,193,78,.12); border: 1px solid rgba(242,193,78,.3); color: #F2D58A; }}
[data-testid="stAlertContentWarning"] p, [data-testid="stAlertContentWarning"] strong {{ color: #F2D58A !important; }}

/* Sidebar menu: sky blue fill for the page you're on. */
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{
  border-radius: 12px; min-height: 44px; padding: 0 12px; transition: background-color .25s; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {{ font-size: 15px; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.08); }}
.st-key-nav_on [data-testid="stPageLink-NavLink"], .st-key-nav_on [data-testid="stPageLink-NavLink"]:hover {{
  background: {SKY} !important; box-shadow: 0 8px 24px rgba(75,156,211,.35); }}
.st-key-nav_on [data-testid="stPageLink-NavLink"] * {{ color: {BG} !important; font-weight: 600; }}
[data-testid="stSidebar"] [class*="st-key-nav_"] {{ margin-bottom: -12px; }}
.debrief-brand {{ font: 600 22px "Space Grotesk", sans-serif; letter-spacing: -0.03em; color: #FFFFFF; padding: 4px 12px 12px; }}

/* Phone menu (top of the page): a glass pill, like the landing page's menu. */
.st-key-top_menu [data-testid="stButtonGroup"] {{ background: {GLASS}; border: 1px solid rgba(255,255,255,.14);
  border-radius: 999px; padding: 4px; width: fit-content; }}
.st-key-top_menu button {{ border: 0 !important; border-radius: 999px !important; background: transparent; }}
.st-key-top_menu button[aria-checked="true"], .st-key-top_menu button[kind="segmented_controlActive"] {{ background: {SKY} !important; }}
.st-key-top_menu button[aria-checked="true"] p, .st-key-top_menu button[kind="segmented_controlActive"] p {{ color: {BG}; font-weight: 600; }}

/* Page header + step tracker (filled sky circles, like the landing page's numbers). */
.debrief-eyebrow {{ display: inline-block; font-size: 13px; color: {SOFT}; border: 1px solid rgba(255,255,255,.2);
  border-radius: 999px; padding: 6px 14px; margin-bottom: 4px; }}
.debrief-steps {{ display: flex; align-items: center; gap: 10px; margin: 2px 0 22px; }}
.debrief-step {{ display: flex; align-items: center; gap: 10px; flex: 1 1 auto; min-width: 0; font-size: 14px; color: {DIM}; }}
.debrief-step:last-child {{ flex: 0 1 auto; }}
.debrief-step .dot {{ width: 30px; height: 30px; flex: none; border-radius: 50%; box-sizing: border-box; display: grid;
  place-items: center; font: 600 13px "Space Grotesk", sans-serif; border: 1px solid rgba(255,255,255,.25); color: {DIM}; }}
.debrief-step.done {{ color: {SOFT}; }}
.debrief-step.done .dot {{ background: rgba(75,156,211,.25); border-color: transparent; color: {SKY_LIGHT}; }}
.debrief-step.now {{ color: #FFFFFF; font-weight: 600; }}
.debrief-step.now .dot {{ background: {SKY}; border-color: {SKY}; color: {BG}; box-shadow: 0 0 18px rgba(75,156,211,.5); }}
.debrief-step .line {{ flex: 1; height: 1px; background: rgba(255,255,255,.14); }}
.debrief-step.done .line {{ background: rgba(75,156,211,.6); }}
.debrief-step span.name {{ white-space: nowrap; }}

/* Notes questions: the one you're on is a glass "spotlight" card with a sky edge. */
.st-key-spotlight {{ border-color: rgba(75,156,211,.65) !important; padding: 22px 26px 18px; margin: 4px 0;
  box-shadow: 0 0 0 1px rgba(75,156,211,.25), 0 22px 50px rgba(0,0,0,.35); }}
.debrief-qcount {{ font-size: 13px; font-weight: 500; color: {SKY_LIGHT}; margin-bottom: -10px; }}
.debrief-q {{ display: flex; align-items: center; gap: 14px; font-size: 16px; color: {DIM}; padding: 6px 2px; }}
.debrief-q .dot {{ width: 30px; height: 30px; flex: none; border-radius: 50%; box-sizing: border-box; display: grid;
  place-items: center; font: 600 13px "Space Grotesk", sans-serif; border: 1px dashed rgba(255,255,255,.25); color: {DIM}; }}
.debrief-q.done .dot {{ background: {SKY}; border: 0; color: {BG}; }}
.debrief-q b {{ font-weight: 600; color: #FFFFFF; }}
.debrief-q.later {{ opacity: .6; }}
.debrief-q.later b {{ color: {DIM}; font-weight: 400; }}
[class*="st-key-qdone_"] {{ margin-bottom: -10px; }}
[class*="st-key-qdone_"] [data-testid="stHorizontalBlock"] {{ gap: 8px; flex-wrap: nowrap; align-items: center; }}
[class*="st-key-qdone_"] [data-testid="stColumn"] {{ min-width: 0 !important; width: auto !important; flex: 1 1 auto; }}
[class*="st-key-qdone_"] [data-testid="stColumn"]:last-child {{ flex: 0 0 auto; }}
[class*="st-key-qdone_"] [data-testid="stColumn"]:last-child [data-testid="stVerticalBlock"] {{ align-items: flex-end; }}

/* Choice tiles: big glass buttons with a title and one line of description. */
[class*="st-key-tile_"] button, [class*="st-key-tileon_"] button {{ min-height: 140px; justify-content: flex-start;
  align-items: flex-start; text-align: left; padding: 22px; border-radius: 20px; background: {GLASS};
  border: 1px solid {LINE}; transition: border-color .3s, box-shadow .3s, transform .3s ease; }}
[class*="st-key-tile_"] button span[data-has-shortcut], [class*="st-key-tileon_"] button span[data-has-shortcut] {{
  display: flex; flex-direction: column; align-items: flex-start; gap: 10px; }}
[class*="st-key-tile_"] button p, [class*="st-key-tileon_"] button p {{ font-size: 14.5px; font-weight: 400; color: {DIM}; line-height: 1.5; text-align: left; }}
[class*="st-key-tile_"] button strong, [class*="st-key-tileon_"] button strong {{ font: 600 19px "Space Grotesk", sans-serif;
  letter-spacing: -0.02em; color: #FFFFFF; }}
[class*="st-key-tile_"] button [data-testid="stIconMaterial"], [class*="st-key-tileon_"] button [data-testid="stIconMaterial"] {{ font-size: 28px; color: {SKY_LIGHT}; }}
[class*="st-key-tile_"] button:hover {{ border-color: rgba(255,255,255,.3); background: {GLASS}; transform: translateY(-4px);
  box-shadow: 0 22px 50px rgba(0,0,0,.4); }}
[class*="st-key-tileon_"] button {{ border: 1px solid {SKY}; box-shadow: 0 0 24px rgba(75,156,211,.3); }}

@media (max-width: 640px) {{ .debrief-step span.name {{ display: none; }} .debrief-step.now span.name {{ display: inline; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""

STEP_NAMES = ["Add notes", "Match names", "Review people", "Copy follow-ups"]


def apply():
    """Add the CSS to the page. Call once per run."""
    st.markdown(CSS, unsafe_allow_html=True)


def eyebrow(text):
    """Small rounded label above a page title, like the landing page's badge."""
    st.markdown(f'<div class="debrief-eyebrow">{text}</div>', unsafe_allow_html=True)


def steps(current):
    """Step tracker: Add notes > Match names > Review people > Copy follow-ups. current = 0..3.

    Finished steps get a check, and the current step is a glowing sky-blue circle.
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
