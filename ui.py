"""
ui.py - Look & feel for the dashboard ("RetailLens"): dark neon glass theme, animated hero,
insight ticker, count-up KPI cards, podiums, insight / profile / simulator cards.
"""

import html

import streamlit as st
import streamlit.components.v1 as components

CYAN, PINK, VIOLET, LIME, AMBER, BLUE, RED, GREEN = (
    "#22d3ee", "#f472b6", "#a78bfa", "#a3e635", "#fbbf24", "#60a5fa", "#fb7185", "#34d399")
INDIGO = VIOLET   # kept for compatibility

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root { --bg:#060616; --glass: rgba(255,255,255,0.045); --line: rgba(255,255,255,0.09);
        --text:#e2e8f0; --muted:#94a3b8; }
html, body, [class*="css"], .stMarkdown, input, textarea, button { font-family:'Inter','Segoe UI',sans-serif; }
h1, h2, h3, h4 { font-family:'Space Grotesk','Segoe UI',sans-serif !important; letter-spacing:-0.4px; }

/* ---------- animated aurora background ---------- */
.stApp { background: var(--bg); color: var(--text); }
.stApp:before {
    content:""; position:fixed; inset:-20%; z-index:0; pointer-events:none;
    background:
      radial-gradient(40% 35% at 15% 10%, rgba(124,58,237,.35), transparent 60%),
      radial-gradient(35% 30% at 85% 5%,  rgba(236,72,153,.25), transparent 60%),
      radial-gradient(40% 40% at 70% 90%, rgba(34,211,238,.18), transparent 60%),
      radial-gradient(30% 30% at 10% 85%, rgba(59,130,246,.18), transparent 60%);
    filter: blur(20px); animation: aurora 18s ease-in-out infinite alternate;
}
.stApp:after {   /* subtle grid */
    content:""; position:fixed; inset:0; z-index:0; pointer-events:none; opacity:.35;
    background-image: linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px);
    background-size: 44px 44px;
    mask-image: radial-gradient(ellipse at 50% 0%, #000 30%, transparent 75%);
}
[data-testid="stAppViewContainer"] > * { position: relative; z-index: 1; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1500px; }

[data-testid="stAppDeployButton"], footer, #MainMenu { display:none !important; }
header[data-testid="stHeader"] { background: transparent; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(17,14,45,.92), rgba(9,9,28,.96));
    border-right: 1px solid var(--line); backdrop-filter: blur(14px);
    min-width: 320px !important; width: 320px !important;
}
.brand { display:flex; align-items:center; gap:12px; margin: 0 0 20px; }
.brand .logo {
    width:48px; height:48px; border-radius:15px; display:grid; place-items:center; font-size:24px;
    background: conic-gradient(from 180deg, #22d3ee, #a78bfa, #f472b6, #22d3ee);
    box-shadow: 0 0 24px rgba(167,139,250,.55); animation: spin-glow 6s linear infinite;
}
.brand .name { font-family:'Space Grotesk'; font-weight:700; font-size:21px; line-height:1.05;
    background: linear-gradient(90deg,#fff,#c4b5fd); -webkit-background-clip:text; color:transparent; }
.brand .tag { font-size:12px; color:var(--muted); }
.side-card { background: var(--glass); border:1px solid var(--line); border-radius:14px;
    padding:12px 14px; font-size:13px; color:#cbd5e1; margin-top:8px; }
.side-card b { color:#67e8f9; }
.meter { height:6px; border-radius:6px; background:rgba(255,255,255,.08); margin-top:8px; overflow:hidden; }
.meter span { display:block; height:100%; border-radius:6px;
    background: linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6); box-shadow:0 0 10px #a78bfa; }

/* ---------- hero ---------- */
.hero {
    position:relative; overflow:hidden; border-radius:28px; padding:38px 220px 34px 40px;
    background: linear-gradient(135deg, rgba(76,29,149,.55), rgba(17,24,39,.55) 55%, rgba(131,24,67,.45));
    border:1px solid rgba(167,139,250,.35);
    box-shadow: 0 0 0 1px rgba(255,255,255,.03) inset, 0 30px 80px -30px rgba(167,139,250,.6);
    backdrop-filter: blur(10px); margin-bottom: 14px; animation: rise .7s ease-out both;
}
.hero:before { content:""; position:absolute; inset:-1px; border-radius:28px; padding:1px; pointer-events:none;
    background: linear-gradient(120deg, #22d3ee, transparent 30%, transparent 70%, #f472b6);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask-composite: xor; mask-composite: exclude; opacity:.8; }
.live { display:inline-flex; align-items:center; gap:8px; font-size:12px; font-weight:700; letter-spacing:2px;
    text-transform:uppercase; color:#a5f3fc; background:rgba(34,211,238,.1); border:1px solid rgba(34,211,238,.35);
    padding:5px 12px; border-radius:999px; }
.live i { width:8px; height:8px; border-radius:50%; background:#22d3ee; box-shadow:0 0 0 0 #22d3ee;
    animation: pulse 1.8s infinite; }
.hero h1 { font-size:46px; font-weight:700; line-height:1.05; margin:16px 0 10px; padding:0;
    background: linear-gradient(90deg, #fff 0%, #c4b5fd 30%, #f9a8d4 55%, #67e8f9 80%, #fff 100%);
    background-size: 200% auto; -webkit-background-clip:text; color:transparent;
    animation: shine 6s linear infinite; }
.hero p { color:#cbd5e1; font-size:16px; margin:0; max-width:780px; }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin-top:20px; }
.chip { background:rgba(255,255,255,.06); border:1px solid var(--line); padding:6px 13px;
    border-radius:999px; font-size:13px; color:#e2e8f0; }
.orb { position:absolute; right:48px; top:50%; width:150px; height:150px; transform:translateY(-50%);
    border-radius:50%; display:grid; place-items:center; font-size:64px;
    background: radial-gradient(circle at 30% 30%, rgba(255,255,255,.25), rgba(167,139,250,.25) 40%, rgba(236,72,153,.15) 70%);
    box-shadow: 0 0 60px rgba(167,139,250,.55), inset 0 0 30px rgba(255,255,255,.15);
    animation: float 5s ease-in-out infinite; }
.orb:after { content:""; position:absolute; inset:-14px; border-radius:50%;
    border:2px dashed rgba(103,232,249,.45); animation: spin 14s linear infinite; }

/* ---------- ticker ---------- */
.ticker { overflow:hidden; border-radius:14px; border:1px solid var(--line); background:rgba(255,255,255,.03);
    margin: 0 0 18px; mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent); }
.ticker .track { display:inline-flex; gap:46px; white-space:nowrap; padding:11px 0; animation: marquee 45s linear infinite; }
.ticker:hover .track { animation-play-state: paused; }
.ticker span { color:#cbd5e1; font-size:14px; }
.ticker b { color:#fff; }
.ticker em { font-style:normal; color:#67e8f9; font-weight:600; }

/* ---------- tabs ---------- */
[role="tablist"] { gap:10px !important; flex-wrap:wrap; border:none !important; padding:6px 0 14px; }
[role="tablist"]:after, [role="tablist"]:before { display:none !important; }
.react-aria-SelectionIndicator { display:none !important; }
[role="tab"] { background:rgba(255,255,255,.04); border:1px solid var(--line); border-radius:14px;
    padding:11px 20px; height:auto; color:#cbd5e1; cursor:pointer; transition:all .25s; }
[role="tab"] p { font-size:15px !important; font-weight:600; }
[role="tab"]:hover { border-color:rgba(167,139,250,.6); transform:translateY(-2px); box-shadow:0 8px 24px -10px rgba(167,139,250,.6); }
[role="tab"][aria-selected="true"] { background:linear-gradient(120deg,#7c3aed,#db2777) !important;
    border-color:transparent !important; box-shadow:0 0 28px -4px rgba(219,39,119,.65); }
[role="tab"][aria-selected="true"] p { color:#fff !important; }

/* ---------- glass cards for charts & tables ---------- */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {
    background: linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.025));
    border:1px solid var(--line); border-radius:20px; padding:10px 8px 4px;
    box-shadow: 0 20px 50px -30px rgba(0,0,0,.8); backdrop-filter: blur(8px);
    animation: rise .6s ease-out both; transition: border-color .3s, box-shadow .3s, transform .3s;
}
[data-testid="stPlotlyChart"]:hover { border-color: rgba(167,139,250,.45);
    box-shadow: 0 0 0 1px rgba(167,139,250,.15), 0 24px 60px -28px rgba(167,139,250,.7); transform: translateY(-2px); }

/* ---------- section titles ---------- */
.section { display:flex; align-items:center; gap:12px; margin:28px 0 12px; }
.section .bar { width:6px; height:28px; border-radius:6px; background:linear-gradient(#22d3ee,#a78bfa,#f472b6);
    box-shadow:0 0 14px #a78bfa; }
.section h3 { margin:0 !important; padding:0 !important; font-size:23px !important; color:#fff !important; font-weight:700 !important; white-space:nowrap; flex-shrink:0; }
.section > span { color:var(--muted); font-size:14px; }

/* ---------- insight cards ---------- */
.insights { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:14px; margin:6px 0 8px; }
.insight { position:relative; overflow:hidden; border-radius:18px; padding:16px 18px;
    background:linear-gradient(160deg, rgba(255,255,255,.07), rgba(255,255,255,.02));
    border:1px solid var(--line); animation: rise .6s ease-out both; transition: transform .25s, box-shadow .25s; }
.insight:hover { transform: translateY(-4px); box-shadow: 0 0 30px -8px var(--c); border-color: var(--c); }
.insight:after { content:""; position:absolute; right:-30px; top:-30px; width:110px; height:110px; border-radius:50%;
    background: radial-gradient(var(--c), transparent 70%); opacity:.25; }
.insight .ic { font-size:24px; filter: drop-shadow(0 0 8px var(--c)); }
.insight .t { font-size:11px; letter-spacing:1.5px; text-transform:uppercase; color:var(--muted); font-weight:700; margin-top:6px; }
.insight .v { font-family:'Space Grotesk'; font-size:20px; font-weight:700; color:#fff; margin-top:2px; line-height:1.25; }
.insight .d { font-size:13px; color:var(--c); margin-top:4px; font-weight:600; }

/* ---------- callout ---------- */
.callout { display:flex; gap:14px; align-items:flex-start; border-radius:18px; padding:16px 20px; margin:14px 0 4px;
    background: linear-gradient(120deg, rgba(34,211,238,.10), rgba(167,139,250,.10), rgba(244,114,182,.10));
    border:1px solid rgba(167,139,250,.35); color:#e2e8f0; font-size:15px; line-height:1.6; }
.callout .ic { font-size:26px; filter: drop-shadow(0 0 10px #a78bfa); }
.callout b { color:#fff; }

/* ---------- podium ---------- */
.podium-wrap { border-radius:22px; padding:18px 16px 0; border:1px solid var(--line);
    background: linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.015)); animation: rise .6s ease-out both; }
.podium-title { font-family:'Space Grotesk'; color:#fff; font-size:17px; font-weight:700; margin-bottom:6px; }
.podium { display:grid; grid-template-columns:1fr 1.1fr 1fr; align-items:end; gap:8px; }
.place { text-align:center; }
.place .who { font-size:12.5px; color:#e2e8f0; font-weight:600; min-height:34px; line-height:1.3; padding:0 4px; }
.place .amt { font-size:13px; font-weight:700; margin:4px 0 6px; }
.place .step { border-radius:14px 14px 0 0; display:grid; place-items:start center; padding-top:10px;
    font-family:'Space Grotesk'; font-weight:700; font-size:28px; color:#fff; animation: grow .9s cubic-bezier(.2,.9,.3,1.2) both; transform-origin: bottom; }
.p1 .step { height:120px; background:linear-gradient(180deg,#fbbf24,#b45309); box-shadow:0 0 34px -4px #fbbf24; animation-delay:.35s; }
.p2 .step { height:88px;  background:linear-gradient(180deg,#e2e8f0,#64748b); box-shadow:0 0 22px -6px #e2e8f0; animation-delay:.2s; }
.p3 .step { height:66px;  background:linear-gradient(180deg,#fb923c,#9a3412); box-shadow:0 0 22px -6px #fb923c; animation-delay:.05s; }
.p1 .amt { color:#fde68a; } .p2 .amt { color:#e2e8f0; } .p3 .amt { color:#fdba74; }
.medal { font-size:30px; display:block; animation: bob 2.6s ease-in-out infinite; }
.p1 .medal { font-size:38px; filter: drop-shadow(0 0 12px #fbbf24); }

/* ---------- profile ---------- */
.profile { border-radius:22px; padding:22px 24px; color:#fff; position:relative; overflow:hidden;
    background: linear-gradient(140deg, rgba(124,58,237,.55), rgba(15,23,42,.7) 55%, rgba(219,39,119,.45));
    border:1px solid rgba(167,139,250,.4); box-shadow:0 0 50px -18px #a78bfa; animation: rise .5s ease-out both; }
.profile .top { display:flex; align-items:center; gap:14px; }
.profile .avatar { width:60px; height:60px; border-radius:50%; display:grid; place-items:center; font-size:28px;
    background: conic-gradient(#22d3ee,#a78bfa,#f472b6,#22d3ee); box-shadow:0 0 22px #a78bfa; }
.profile .id { font-family:'Space Grotesk'; font-size:23px; font-weight:700; }
.profile .badge { display:inline-block; padding:3px 12px; border-radius:999px; font-size:12px; font-weight:700;
    background:#fbbf24; color:#1f1300; margin-top:4px; box-shadow:0 0 14px #fbbf24aa; }
.profile .stats { display:grid; grid-template-columns:repeat(2,1fr); gap:12px; margin-top:18px; }
.profile .stat { background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.12); border-radius:14px; padding:10px 12px; }
.profile .stat .l { font-size:12px; color:#c4b5fd; }
.profile .stat .n { font-family:'Space Grotesk'; font-size:21px; font-weight:700; }
.profile .fav { margin-top:16px; font-size:13px; color:#e0e7ff; }

/* ---------- simulator ---------- */
.bigstat { border-radius:24px; padding:26px 28px; text-align:center; position:relative; overflow:hidden;
    background: radial-gradient(120% 120% at 50% 0%, rgba(52,211,153,.22), rgba(15,23,42,.6) 60%);
    border:1px solid rgba(52,211,153,.45); box-shadow:0 0 60px -20px #34d399; }
.bigstat .l { color:#a7f3d0; font-size:13px; letter-spacing:2px; text-transform:uppercase; font-weight:700; }
.bigstat .n { font-family:'Space Grotesk'; font-size:52px; font-weight:700; color:#fff; line-height:1.1; margin:8px 0;
    text-shadow: 0 0 30px rgba(52,211,153,.7); }
.bigstat .d { display:inline-block; font-weight:700; color:#052e16; background:#34d399; border-radius:999px; padding:4px 14px; }
.bigstat .s { color:#cbd5e1; font-size:13px; margin-top:10px; }
.plan { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:12px; margin-top:8px; }
.step-card { border-radius:16px; padding:14px 16px; border:1px solid var(--line); background:rgba(255,255,255,.04); }
.step-card .n { font-family:'Space Grotesk'; font-weight:700; color:#67e8f9; font-size:13px; letter-spacing:1px; }
.step-card .h { color:#fff; font-weight:700; margin:4px 0; }
.step-card .p { color:#cbd5e1; font-size:13px; line-height:1.5; }
.step-card .g { color:#34d399; font-weight:700; font-size:14px; margin-top:6px; }

.footer { text-align:center; color:#64748b; font-size:13px; margin-top:46px; }
.footer b { background:linear-gradient(90deg,#22d3ee,#f472b6); -webkit-background-clip:text; color:transparent; }

/* ---------- widgets ---------- */
.stDownloadButton button, .stButton button { background:linear-gradient(120deg,#7c3aed,#db2777) !important; color:#fff !important;
    border:none !important; border-radius:12px !important; font-weight:700; padding:9px 20px;
    box-shadow:0 0 22px -6px #db2777; transition: transform .2s, box-shadow .2s; }
.stDownloadButton button:hover, .stButton button:hover { transform:translateY(-2px); box-shadow:0 0 30px -4px #db2777; }
[data-testid="stExpander"] { border:1px solid var(--line) !important; border-radius:16px !important; background:rgba(255,255,255,.03); }

/* ---------- keyframes ---------- */
@keyframes rise { from { opacity:0; transform:translateY(16px);} to { opacity:1; transform:none; } }
@keyframes aurora { 0% { transform: translate(0,0) rotate(0deg) scale(1);} 50% { transform: translate(3%,-2%) rotate(8deg) scale(1.08);} 100% { transform: translate(-3%,3%) rotate(-6deg) scale(1.02);} }
@keyframes shine { to { background-position: 200% center; } }
@keyframes pulse { 0% { box-shadow:0 0 0 0 rgba(34,211,238,.7);} 70% { box-shadow:0 0 0 10px rgba(34,211,238,0);} 100% { box-shadow:0 0 0 0 rgba(34,211,238,0);} }
@keyframes float { 0%,100% { transform:translateY(-50%);} 50% { transform:translateY(-58%);} }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes spin-glow { 0%,100% { box-shadow:0 0 18px rgba(34,211,238,.6);} 50% { box-shadow:0 0 30px rgba(244,114,182,.8);} }
@keyframes marquee { from { transform: translateX(0);} to { transform: translateX(-50%);} }
@keyframes grow { from { transform: scaleY(0);} to { transform: scaleY(1);} }
@keyframes bob { 0%,100% { transform: translateY(0);} 50% { transform: translateY(-5px);} }
@media (max-width: 1100px) { .orb { display:none; } .hero { padding-right:40px; } .hero h1 { font-size:34px; } }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def brand():
    st.sidebar.markdown("""
<div class="brand"><div class="logo">🛍️</div>
<div><div class="name">RetailLens</div><div class="tag">Retail analytics cockpit</div></div></div>
""", unsafe_allow_html=True)


def side_meter(shown, total):
    pct = shown / total * 100 if total else 0
    st.sidebar.markdown(f"""
<div class="side-card">📦 Showing <b>{shown:,}</b> of {total:,} rows
<div class="meter"><span style="width:{pct:.1f}%"></span></div></div>
<div class="side-card">🗂️ <b>Dataset:</b> UCI Online Retail. A UK online gift retailer whose
customers are mostly wholesalers. 1 Dec 2010 – 9 Dec 2011.</div>
<div class="side-card">💡 <b>Tip:</b> every chart is interactive. Hover, zoom, or press ▶ on the animated ones.</div>
""", unsafe_allow_html=True)


def hero(start, end, rows):
    st.markdown(f"""
<div class="hero">
  <span class="live"><i></i> Live analytics · {rows:,} transactions</span>
  <h1>Online Retail Sales &amp; Customer Behaviour</h1>
  <p>What sells, who buys, when they buy, what comes back, and what to do next.
     A full year of a UK online gift retailer, cleaned, segmented and turned into strategy.</p>
  <div class="chips">
    <span class="chip">📅 {start:%d %b %Y} → {end:%d %b %Y}</span>
    <span class="chip">🤖 Ask anything</span>
    <span class="chip">🧠 RFM segmentation</span>
    <span class="chip">🛍️ Basket recommendations</span>
    <span class="chip">🔮 Forecast &amp; anomalies</span>
    <span class="chip">⚔️ Head-to-head</span>
    <span class="chip">🚀 What-if simulator</span>
  </div>
  <div class="orb">🛒</div>
</div>""", unsafe_allow_html=True)


def ticker(items):
    body = "".join(f"<span>{t}</span>" for t in items)
    st.markdown(f'<div class="ticker"><div class="track">{body}{body}</div></div>', unsafe_allow_html=True)


def section(title, sub=""):
    st.markdown(f'<div class="section"><div class="bar"></div><h3>{title}</h3><span>{sub}</span></div>',
                unsafe_allow_html=True)


def callout(text, icon="💡"):
    st.markdown(f'<div class="callout"><div class="ic">{icon}</div><div>{text}</div></div>', unsafe_allow_html=True)


def insight_cards(items):
    """items: list of (icon, title, value, detail, colour)."""
    cards = "".join(
        f'<div class="insight" style="--c:{c};animation-delay:{i * 0.07:.2f}s">'
        f'<div class="ic">{ic}</div><div class="t">{t}</div><div class="v">{html.escape(str(v))}</div>'
        f'<div class="d">{d}</div></div>' for i, (ic, t, v, d, c) in enumerate(items))
    st.markdown(f'<div class="insights">{cards}</div>', unsafe_allow_html=True)


def podium(title, top3):
    """top3: list of (name, amount_text) ordered 1st, 2nd, 3rd."""
    top3 = (list(top3) + [("–", "")] * 3)[:3]
    order = [(2, "🥈", top3[1]), (1, "🥇", top3[0]), (3, "🥉", top3[2])]
    places = "".join(
        f'<div class="place p{p}"><span class="medal">{m}</span>'
        f'<div class="who">{html.escape(str(n)[:38])}</div><div class="amt">{a}</div>'
        f'<div class="step">{p}</div></div>' for p, m, (n, a) in order)
    st.markdown(f'<div class="podium-wrap"><div class="podium-title">{title}</div>'
                f'<div class="podium">{places}</div></div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Animated KPI cards (iframe so the count-up JavaScript can run)
# --------------------------------------------------------------------------- #
def _sparkline(values, colour, w=150, h=42):
    vals = [float(v) for v in values if v == v]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = [(i * w / (len(vals) - 1), h - 4 - (v - lo) / rng * (h - 8)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    gid = "g" + colour.strip("#")
    return (f'<svg width="100%" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{colour}" stop-opacity=".45"/>'
            f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></linearGradient></defs>'
            f'<polygon points="0,{h} {line} {w},{h}" fill="url(#{gid})"/>'
            f'<polyline points="{line}" fill="none" stroke="{colour}" stroke-width="2.4" '
            f'stroke-linejoin="round" stroke-linecap="round" class="spark" style="filter:drop-shadow(0 0 4px {colour})"/></svg>')


def kpi_cards(cards):
    items = ""
    for i, c in enumerate(cards):
        items += f"""
<div class="card" style="--c:{c['colour']};animation-delay:{i * 0.08:.2f}s">
  <div class="row"><div class="icon">{c['icon']}</div><div class="label">{c['label']}</div>
    <div class="tag">{c.get('tag', '')}</div></div>
  <div class="value" data-target="{c['value']}" data-dec="{c.get('decimals', 0)}"
       data-pre="{c.get('prefix', '')}" data-suf="{c.get('suffix', '')}">{c.get('prefix', '')}0{c.get('suffix', '')}</div>
  <div class="note">{c.get('note', '')}</div>
  <div class="spark-wrap">{_sparkline(c.get('series', []), c['colour'])}</div>
</div>"""
    components.html(f"""
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  body {{ margin:0; font-family:'Inter','Segoe UI',sans-serif; background:transparent; }}
  .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; padding:6px 4px 16px; }}
  .card {{ position:relative; overflow:hidden; border-radius:20px; padding:15px 17px 6px;
          background:linear-gradient(160deg, rgba(255,255,255,.08), rgba(255,255,255,.02));
          border:1px solid rgba(255,255,255,.09); opacity:0; animation: rise .7s ease-out forwards;
          transition: transform .3s, box-shadow .3s, border-color .3s; }}
  .card:hover {{ transform: translateY(-5px); border-color: var(--c); box-shadow: 0 0 36px -10px var(--c); }}
  .card:before {{ content:""; position:absolute; left:0; right:0; top:0; height:2px;
                 background:linear-gradient(90deg, transparent, var(--c), transparent); }}
  .card:after {{ content:""; position:absolute; right:-40px; top:-40px; width:130px; height:130px; border-radius:50%;
                background: radial-gradient(var(--c), transparent 70%); opacity:.18; }}
  .row {{ display:flex; align-items:center; gap:10px; }}
  .icon {{ width:36px; height:36px; border-radius:11px; display:grid; place-items:center; font-size:17px;
          background: color-mix(in srgb, var(--c) 18%, transparent); border:1px solid color-mix(in srgb, var(--c) 45%, transparent); }}
  .label {{ font-size:13px; color:#cbd5e1; font-weight:600; }}
  .tag {{ margin-left:auto; font-size:11px; color:var(--c); font-weight:700; }}
  .value {{ font-family:'Space Grotesk','Segoe UI',sans-serif; font-weight:700; font-size:31px; color:#fff;
           margin-top:9px; white-space:nowrap; text-shadow:0 0 22px color-mix(in srgb, var(--c) 60%, transparent); }}
  .note {{ font-size:12px; color:#94a3b8; min-height:16px; }}
  .spark-wrap {{ margin:4px -17px -6px; }}
  .spark {{ stroke-dasharray:700; stroke-dashoffset:700; animation: draw 1.8s ease-out .3s forwards; }}
  @keyframes rise {{ from {{ opacity:0; transform:translateY(18px) scale(.98); }} to {{ opacity:1; transform:none; }} }}
  @keyframes draw {{ to {{ stroke-dashoffset:0; }} }}
</style>
<div class="grid">{items}</div>
<script>
  document.querySelectorAll('.value').forEach(el => {{
    const target = parseFloat(el.dataset.target), dec = +el.dataset.dec, pre = el.dataset.pre,
          suf = el.dataset.suf, t0 = performance.now(), dur = 1600;
    const fmt = v => pre + v.toLocaleString('en-GB', {{minimumFractionDigits: dec, maximumFractionDigits: dec}}) + suf;
    const step = now => {{ const p = Math.min((now - t0) / dur, 1), e = 1 - Math.pow(1 - p, 4);
      el.textContent = fmt(target * e); if (p < 1) requestAnimationFrame(step); }};
    requestAnimationFrame(step);
  }});
</script>""", height=365, scrolling=False)


def profile_card(cid, country, segment, spend, orders, last_days, aov, favourites):
    favs = "".join(f"<li>{html.escape(f)}</li>" for f in favourites)
    st.markdown(f"""
<div class="profile">
  <div class="top"><div class="avatar">👤</div>
    <div><div class="id">Customer #{cid}</div>
    <div style="font-size:13px;color:#c4b5fd">📍 {html.escape(country)}</div>
    <span class="badge">{html.escape(segment)}</span></div></div>
  <div class="stats">
    <div class="stat"><div class="l">Total spend</div><div class="n">£{spend:,.0f}</div></div>
    <div class="stat"><div class="l">Orders</div><div class="n">{orders:,}</div></div>
    <div class="stat"><div class="l">Avg order</div><div class="n">£{aov:,.0f}</div></div>
    <div class="stat"><div class="l">Last purchase</div><div class="n">{last_days} days ago</div></div>
  </div>
  <div class="fav"><b>❤️ Favourite products</b><ol>{favs}</ol></div>
</div>""", unsafe_allow_html=True)


def bigstat(label, value, delta, sub):
    st.markdown(f'<div class="bigstat"><div class="l">{label}</div><div class="n">{value}</div>'
                f'<span class="d">{delta}</span><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def plan_cards(steps):
    """steps: list of (title, text, gain_text)."""
    body = "".join(f'<div class="step-card"><div class="n">STEP {i + 1}</div><div class="h">{h}</div>'
                   f'<div class="p">{p}</div><div class="g">{g}</div></div>'
                   for i, (h, p, g) in enumerate(steps))
    st.markdown(f'<div class="plan">{body}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Colour themes (sidebar switcher)
# --------------------------------------------------------------------------- #
THEMES = {
    "🌌 Neon Aurora": None,                                   # the default look in CSS above
    "🌅 Sunset Blaze": ("#fb923c", "#f43f5e", "#facc15"),
    "🟢 Matrix": ("#22c55e", "#14b8a6", "#a3e635"),
    "🧊 Arctic Ice": ("#38bdf8", "#818cf8", "#e0f2fe"),
    "👑 Royal Gold": ("#f59e0b", "#a855f7", "#fde68a"),
}


def _rgba(hex_colour, a):
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def apply_theme(name):
    cols = THEMES.get(name)
    if not cols:
        return
    c1, c2, c3 = cols
    st.markdown(f"""<style>
.stApp:before {{ background:
  radial-gradient(40% 35% at 15% 10%, {_rgba(c1, .35)}, transparent 60%),
  radial-gradient(35% 30% at 85% 5%, {_rgba(c2, .28)}, transparent 60%),
  radial-gradient(40% 40% at 70% 90%, {_rgba(c3, .16)}, transparent 60%),
  radial-gradient(30% 30% at 10% 85%, {_rgba(c2, .15)}, transparent 60%) !important; }}
.hero {{ background: linear-gradient(135deg, {_rgba(c1, .45)}, rgba(17,24,39,.6) 55%, {_rgba(c2, .40)}) !important;
        border-color:{_rgba(c1, .45)} !important; box-shadow: 0 30px 80px -30px {_rgba(c1, .7)} !important; }}
.hero:before {{ background: linear-gradient(120deg, {c3}, transparent 30%, transparent 70%, {c2}) !important; }}
.hero h1 {{ background-image: linear-gradient(90deg,#fff 0%, {c3} 30%, {c1} 55%, {c2} 80%, #fff 100%) !important; }}
.orb {{ box-shadow: 0 0 60px {_rgba(c1, .6)}, inset 0 0 30px rgba(255,255,255,.15) !important; }}
.brand .logo {{ background: conic-gradient(from 180deg, {c1}, {c2}, {c3}, {c1}) !important; }}
[role="tab"][aria-selected="true"] {{ background: linear-gradient(120deg, {c1}, {c2}) !important;
        box-shadow: 0 0 28px -4px {c2} !important; }}
[role="tab"]:hover {{ border-color:{c1} !important; }}
.stDownloadButton button, .stButton button {{ background: linear-gradient(120deg, {c1}, {c2}) !important;
        box-shadow: 0 0 22px -6px {c2} !important; }}
.section .bar, .meter span {{ background: linear-gradient({c1}, {c2}, {c3}) !important; box-shadow: 0 0 14px {c1} !important; }}
.ticker em, .side-card b, .step-card .n {{ color:{c3} !important; }}
.callout {{ background: linear-gradient(120deg, {_rgba(c1, .12)}, {_rgba(c2, .10)}, {_rgba(c3, .08)}) !important;
        border-color:{_rgba(c1, .4)} !important; }}
.ask-card {{ border-color:{_rgba(c1, .55)} !important; box-shadow: 0 0 50px -16px {c1} !important; }}
</style>""", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Ask RetailLens + VS scoreboard + forecast hero
# --------------------------------------------------------------------------- #
EXTRA_CSS = """<style>
.ask-head { display:flex; align-items:center; gap:14px; margin:8px 0 10px; }
.ask-head .bot { width:46px; height:46px; border-radius:14px; display:grid; place-items:center; font-size:24px;
   background: conic-gradient(from 90deg,#22d3ee,#a78bfa,#f472b6,#22d3ee); animation: spin-glow 4s linear infinite; }
.ask-head .t { font-family:"Space Grotesk"; font-size:23px; font-weight:700; color:#fff; line-height:1.2; }
.ask-head > div > span { display:block; color:#94a3b8; font-size:13.5px; }
.ask-card { position:relative; overflow:hidden; border-radius:20px; padding:18px 22px; margin:10px 0 6px;
   background: linear-gradient(135deg, rgba(34,211,238,.10), rgba(15,23,42,.65) 50%, rgba(167,139,250,.14));
   border:1px solid rgba(167,139,250,.5); box-shadow: 0 0 50px -16px #a78bfa; animation: rise .45s ease-out both; }
.ask-card:after { content:""; position:absolute; top:0; left:-60%; width:40%; height:100%;
   background: linear-gradient(90deg, transparent, rgba(255,255,255,.08), transparent); animation: sweep 2.4s ease-out .2s 1 both; }
.ask-card .who { font-size:11px; letter-spacing:2px; text-transform:uppercase; color:#67e8f9; font-weight:700; }
.ask-card .q { color:#94a3b8; font-size:13px; margin-top:2px; font-style:italic; }
.ask-card .h { font-family:'Space Grotesk'; font-size:25px; font-weight:700; color:#fff; margin-top:8px; line-height:1.25; }
.ask-card .h .ic { margin-right:8px; filter: drop-shadow(0 0 10px #a78bfa); }
.ask-card .d { color:#cbd5e1; font-size:15px; margin-top:6px; line-height:1.6; }
.ask-card .d b { color:#fff; }
.ask-card .cursor { display:inline-block; width:9px; height:18px; background:#67e8f9; margin-left:4px;
   vertical-align:-3px; animation: blink 1s steps(1) infinite; }

.vs { display:grid; grid-template-columns: 1fr 120px 1fr; gap:0; align-items:stretch; margin:6px 0 10px; }
.vs .side { border-radius:24px; padding:22px 24px; position:relative; overflow:hidden; animation: rise .5s ease-out both; }
.vs .a { background: linear-gradient(135deg, rgba(34,211,238,.22), rgba(15,23,42,.7)); border:1px solid rgba(34,211,238,.5);
   box-shadow: 0 0 50px -20px #22d3ee; }
.vs .b { background: linear-gradient(225deg, rgba(244,114,182,.22), rgba(15,23,42,.7)); border:1px solid rgba(244,114,182,.5);
   box-shadow: 0 0 50px -20px #f472b6; text-align:right; }
.vs .flag { display:inline-grid; place-items:center; width:58px; height:58px; border-radius:50%;
   font-family:'Space Grotesk'; font-size:20px; font-weight:800; color:#fff; letter-spacing:1px; }
.vs .a .flag { background:radial-gradient(circle at 30% 30%, #67e8f9, #0e7490); box-shadow:0 0 26px #22d3ee; }
.vs .b .flag { background:radial-gradient(circle at 30% 30%, #f9a8d4, #be185d); box-shadow:0 0 26px #f472b6; }
.vs .name { font-family:'Space Grotesk'; font-size:28px; font-weight:700; color:#fff; margin:6px 0 2px; }
.vs .wins { font-size:13px; font-weight:700; letter-spacing:1px; }
.vs .a .wins { color:#67e8f9; } .vs .b .wins { color:#f9a8d4; }
.vs .mid { display:grid; place-items:center; }
.vs .badge { width:86px; height:86px; border-radius:50%; display:grid; place-items:center; font-family:'Space Grotesk';
   font-size:30px; font-weight:800; color:#fff; background: conic-gradient(#22d3ee, #a78bfa, #f472b6, #22d3ee);
   box-shadow: 0 0 40px #a78bfa; animation: pulse-vs 2s ease-in-out infinite; }
.vs .crown { position:absolute; top:14px; font-size:13px; font-weight:800; padding:4px 12px; border-radius:999px;
   background:#fbbf24; color:#1f1300; box-shadow:0 0 18px #fbbf24; }
.vs .a .crown { right:16px; } .vs .b .crown { left:16px; }
.score { display:grid; grid-template-columns: 1fr auto 1fr; gap:10px; align-items:center; padding:9px 4px;
   border-bottom:1px solid rgba(255,255,255,.06); }
.score .l, .score .r { font-family:'Space Grotesk'; font-size:18px; font-weight:700; color:#64748b; }
.score .r { text-align:right; }
.score .win { color:#fff; text-shadow:0 0 16px currentColor; }
.score .l.win { color:#67e8f9; } .score .r.win { color:#f9a8d4; }
.score .m { font-size:12px; letter-spacing:1.5px; text-transform:uppercase; color:#94a3b8; font-weight:700; text-align:center; min-width:150px; }
.score .barwrap { grid-column: 1 / -1; display:flex; height:6px; border-radius:6px; overflow:hidden; background:rgba(255,255,255,.06); }
.score .barwrap .x { background:linear-gradient(90deg,#0891b2,#22d3ee); } .score .barwrap .y { background:linear-gradient(90deg,#f472b6,#be185d); }
.scoreboard { border-radius:22px; padding:10px 20px 14px; border:1px solid rgba(255,255,255,.09);
   background: linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.015)); }
[data-testid="stPills"] button, [data-testid="stButtonGroup"] button { background:rgba(255,255,255,.05) !important;
   border:1px solid rgba(167,139,250,.35) !important; color:#e2e8f0 !important; border-radius:999px !important;
   transition: all .2s; }
[data-testid="stButtonGroup"] button:hover { border-color:#22d3ee !important; box-shadow:0 0 18px -4px #22d3ee; transform:translateY(-1px); }
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[kind*="Active"] {
   background:linear-gradient(120deg,#0891b2,#7c3aed) !important; border-color:transparent !important; color:#fff !important; }
[data-testid="stTextInput"] input { border-radius:14px !important; font-size:16px !important; padding:12px 16px !important; }
[data-testid="stTextInput"] > div > div { border-radius:14px !important; border:1px solid rgba(167,139,250,.45) !important;
   background:rgba(255,255,255,.04) !important; box-shadow:0 0 30px -14px #a78bfa; }
@keyframes sweep { to { left:130%; } }
@keyframes blink { 50% { opacity:0; } }
@keyframes pulse-vs { 0%,100% { transform:scale(1); } 50% { transform:scale(1.08); box-shadow:0 0 60px #f472b6; } }
</style>"""

CODES = {"United Kingdom": "GB", "Germany": "DE", "France": "FR", "Ireland": "IE", "Netherlands": "NL",
         "Spain": "ES", "Belgium": "BE", "Switzerland": "CH", "Portugal": "PT", "Australia": "AU",
         "Norway": "NO", "Italy": "IT", "Channel Islands": "JE", "Finland": "FI", "Cyprus": "CY",
         "Sweden": "SE", "Austria": "AT", "Denmark": "DK", "Japan": "JP", "Poland": "PL", "USA": "US",
         "Israel": "IL", "Singapore": "SG", "Iceland": "IS", "Canada": "CA", "Greece": "GR", "Malta": "MT",
         "United Arab Emirates": "AE", "Lebanon": "LB", "Lithuania": "LT", "Brazil": "BR", "Czech Republic": "CZ",
         "Bahrain": "BH", "Saudi Arabia": "SA", "RSA": "ZA", "European Community": "EU"}


def code(country):
    return CODES.get(country, country[:2].upper())


def inject_extra_css():
    st.markdown(EXTRA_CSS, unsafe_allow_html=True)


def ask_header():
    st.markdown('<div class="ask-head"><div class="bot">🤖</div><div><div class="t">Ask RetailLens</div>'
                '<span>type a question in plain English, or tap a suggestion</span></div></div>',
                unsafe_allow_html=True)


def ask_answer(question, ans):
    st.markdown(f"""<div class="ask-card"><div class="who">✦ RetailLens answer</div>
<div class="q">“{html.escape(question)}”</div>
<div class="h"><span class="ic">{ans['icon']}</span>{html.escape(ans['headline'])}</div>
<div class="d">{ans['detail']}<span class="cursor"></span></div></div>""", unsafe_allow_html=True)


def vs_board(a_name, a, b_name, b, fmt):
    """a, b: dicts of metric -> value. fmt: metric -> format function."""
    wins_a = sum(a[m] > b[m] for m in a)
    wins_b = sum(b[m] > a[m] for m in a)
    crown_a = '<span class="crown">👑 WINNER</span>' if wins_a > wins_b else ""
    crown_b = '<span class="crown">👑 WINNER</span>' if wins_b > wins_a else ""
    st.markdown(f"""<div class="vs">
<div class="side a">{crown_a}<div class="flag">{code(a_name)}</div><div class="name">{html.escape(a_name)}</div>
  <div class="wins">WINS {wins_a} OF {len(a)} ROUNDS</div></div>
<div class="mid"><div class="badge">VS</div></div>
<div class="side b">{crown_b}<div class="flag">{code(b_name)}</div><div class="name">{html.escape(b_name)}</div>
  <div class="wins">WINS {wins_b} OF {len(a)} ROUNDS</div></div></div>""", unsafe_allow_html=True)
    rows = ""
    for m in a:
        x, y = a[m], b[m]
        tot = (x + y) or 1
        rows += (f'<div class="score"><div class="l {"win" if x > y else ""}">{fmt[m](x)}</div>'
                 f'<div class="m">{m}</div><div class="r {"win" if y > x else ""}">{fmt[m](y)}</div>'
                 f'<div class="barwrap"><div class="x" style="width:{x / tot * 100:.1f}%"></div>'
                 f'<div class="y" style="width:{y / tot * 100:.1f}%"></div></div></div>')
    st.markdown(f'<div class="scoreboard">{rows}</div>', unsafe_allow_html=True)
