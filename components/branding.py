import html
import re

import streamlit as st

import config
from database.db import Database

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button
  {font-family:'Inter','Segoe UI',system-ui,sans-serif;}
h1,h2,h3,h4 {font-family:'Space Grotesk','Segoe UI',system-ui,sans-serif !important;color:#FFF;}
.block-container {max-width:1220px;padding-top:3.5rem;}
.stApp {background:linear-gradient(160deg,#06121F,#0A1D2E 55%,#06121F);}
.stApp::before {content:"";position:fixed;inset:-10%;pointer-events:none;
  background:radial-gradient(circle at 28% 22%,rgba(45,226,210,.38),transparent 24%),
   radial-gradient(circle at 82% 48%,rgba(45,226,210,.26),transparent 22%),
   radial-gradient(circle at 45% 88%,rgba(40,140,190,.34),transparent 28%);
  animation:aurora 16s ease-in-out infinite alternate;}
@keyframes aurora {to {transform:translate(7%,-6%) scale(1.12);}}
/* Frosted glass: translucent fill, blur, bright top edge, soft shadow. */
.hero,.pillar,.kpi,.live,.stPlotlyChart,[data-testid="stSidebar"],[data-testid="stExpander"] details,
[data-testid="stForm"],[data-testid="stAlertContainer"],[data-testid="stDataFrame"],
.st-key-glass-detail,[class*="st-key-glass"] {
  background:linear-gradient(135deg,rgba(255,255,255,.11),rgba(255,255,255,.03)) !important;
  backdrop-filter:blur(18px) saturate(150%);-webkit-backdrop-filter:blur(18px) saturate(150%);
  border:1px solid rgba(255,255,255,.16) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 12px 32px rgba(0,0,0,.35);}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stAlertContainer"] * {color:#DCEEF2 !important;}
[data-testid="stAlertContainer"] > div {background:transparent !important;}
[data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] span {color:#DCEEF2;}
.stButton button[kind="primary"], .stFormSubmitButton button[kind^="primary"] {border:0;color:#FFF;
  background:linear-gradient(100deg,#0B7A6F,#0E6E8C);box-shadow:0 4px 20px rgba(45,226,210,.35);}
.stPlotlyChart {border-radius:16px;overflow:hidden;}
.hero {position:relative;overflow:hidden;border-radius:22px;padding:40px 36px;margin-bottom:18px;}
.hero h1 {font-size:3rem;margin:0;padding:0;position:relative;}
.hero p {position:relative;margin:8px 0 0;color:#DCEEF2;max-width:60%;}
.hero .tag {color:#5EEAD4;font-weight:600;font-size:1.2rem;}
.net {position:absolute;right:0;top:0;height:100%;width:46%;}
.net line {stroke:rgba(255,255,255,.35);stroke-width:1;stroke-dasharray:5 7;animation:dash 3s linear infinite;}
.net circle {animation:pulse 3s ease-in-out infinite;transform-box:fill-box;transform-origin:center;}
@keyframes dash {to {stroke-dashoffset:-24;}}
@keyframes pulse {50% {transform:scale(1.7);opacity:.55;}}
.grid {display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));margin-bottom:16px;}
.pillar,.kpi {border-radius:18px;padding:16px 18px;animation:rise .7s ease both;
  transition:transform .25s,box-shadow .25s;}
.pillar:hover,.kpi:hover {transform:translateY(-5px);box-shadow:inset 0 1px 0 rgba(255,255,255,.3),0 14px 34px -8px rgba(45,226,210,.45);}
@keyframes rise {from {opacity:0;transform:translateY(16px);}}
.pillar b {color:#5EEAD4;font-family:'Space Grotesk',sans-serif;}
.pillar span {display:block;color:#B4CDD6;font-size:.9rem;margin-top:4px;}
.kpi small {color:#B4CDD6;font-size:.88rem;}
.kpi .num {font:700 2.3rem 'Space Grotesk',sans-serif;color:#FFF;}
@property --n {syntax:'<integer>';initial-value:0;inherits:false;}
.count {--n:var(--to);counter-reset:n var(--n);animation:up 1.6s ease-out;}
.count::after {content:counter(n) var(--unit,"");}
@keyframes up {from {--n:0;}}
.spark {display:flex;align-items:flex-end;gap:4px;height:34px;margin-top:6px;}
.spark i {flex:1;border-radius:3px;background:linear-gradient(#5EEAD4,#14808F);transform-origin:bottom;
  animation:grow 1s ease both;}
@keyframes grow {from {transform:scaleY(0);}}
.live {display:flex;gap:12px;align-items:center;overflow:hidden;
  border-radius:999px;padding:8px 16px;margin-bottom:16px;}
.dot {flex:none;width:10px;height:10px;border-radius:50%;background:#2DE2D2;
  box-shadow:0 0 12px #2DE2D2;animation:pulse 1.6s infinite;}
.track {overflow:hidden;white-space:nowrap;flex:1;}
.track div {display:inline-block;animation:ticker 45s linear infinite;}
.track:hover div {animation-play-state:paused;}
.track span {margin-right:48px;color:#DCEEF2;}
@keyframes ticker {to {transform:translateX(-50%);}}
.badge {display:inline-block;border-radius:999px;padding:3px 11px;font-size:.8rem;font-weight:600;
  margin:0 6px 6px 0;border:1px solid #33596C;background:rgba(255,255,255,.08);color:#EAF6F8;}
.p-Critical {background:#E6FFFB;color:#06303A;border-color:#E6FFFB;box-shadow:0 0 14px #5EEAD4;}
.p-High {background:#2DD4BF;color:#06303A;border-color:#2DD4BF;}
.p-Medium {background:#14606E;color:#FFF;}
.p-Low {background:rgba(94,234,212,.12);color:#EAF6F8;}
@media (max-width:700px) {.net {opacity:.25;width:100%;} .hero p {max-width:100%;} .hero {padding:26px 20px;}}
@media (prefers-reduced-motion:reduce) {.stApp *,.stApp::before {animation:none !important;transition:none !important;}}
</style>
"""


@st.cache_resource
def get_db() -> Database:
    return Database()


def safe(text) -> str:
    """Escape user text for st.markdown so it cannot form links, images or HTML."""
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~$:])", r"\\\1", str(text or ""))


def badge(text: str, kind: str = "") -> str:
    return f'<span class="badge {kind}">{html.escape(text)}</span>'


def page_header(title: str, description: str):
    st.title(title)
    st.caption(description)


def _network() -> str:
    nodes = [(60, 60), (150, 30), (250, 80), (340, 40), (110, 150), (220, 170), (330, 140),
             (170, 100), (390, 100)]
    links = [(0, 1), (1, 7), (7, 2), (2, 3), (0, 4), (4, 7), (4, 5), (5, 7), (5, 6), (6, 2),
             (6, 8), (3, 8)]
    colours = ["#2DE2D2", "#BFE9F0", "#2AA7B8", "#5EEAD4"]
    lines = "".join(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" '
                    f'y2="{nodes[b][1]}"/>' for a, b in links)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{colours[i % 4]}" '
                   f'style="animation-delay:{i * .3:.1f}s"/>' for i, (x, y) in enumerate(nodes))
    return (f'<svg class="net" viewBox="0 0 420 200" preserveAspectRatio="xMidYMid meet" '
            f'aria-hidden="true">{lines}{dots}</svg>')


def hero():
    st.markdown(
        f'<div class="hero">{_network()}<h1>CIVIQ AI</h1>'
        '<p class="tag">Smarter Cities. Stronger Communities.</p>'
        '<p>Civic Intelligence Platform. Turning civic concerns into intelligent action.</p></div>',
        unsafe_allow_html=True)
    pillars = [
        ("The problem", "Civic reports are scattered and hard to prioritise."),
        ("The solution", "Each report becomes structured, trackable civic intelligence."),
        ("The innovation", "AI classification, duplicate detection, priority and hotspots."),
        ("The impact", "Better visibility for more informed local decisions."),
    ]
    st.markdown('<div class="grid">' + "".join(
        f'<div class="pillar"><b>{n}</b><span>{t}</span></div>'
        for n, t in pillars) + "</div>", unsafe_allow_html=True)


def sample_notice(df):
    if not df.empty and df["is_demo"].any():
        st.info("Includes fictional sample data: localities, coordinates and reports "
                "marked as sample are for demonstration only.", icon=":material/science:")


def source_label(analysis: dict):
    if analysis.get("source") == "rule-based":
        st.warning("Rule-based result, not AI-generated. " + analysis.get("note", ""),
                   icon=":material/rule:")
    else:
        st.info(f"AI-generated estimate by {analysis.get('source')}. It may be wrong and "
                "needs human review.", icon=":material/auto_awesome:")


def setup():
    st.markdown(CSS, unsafe_allow_html=True)
    st.logo(str(config.ROOT / "assets" / "logo.svg"), size="large")
    with st.sidebar:
        st.markdown("**Smarter Cities. Stronger Communities.**")
        st.caption("Civic Intelligence Platform")
        st.caption("Hackathon prototype. Not connected to any government system. "
                   "For immediate danger, contact your local emergency services.")
