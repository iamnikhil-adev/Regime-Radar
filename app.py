import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from regime_radar.backtest import backtest
from regime_radar.config import TRAIN_END
from regime_radar.features import build_features
from regime_radar.regimes import MODEL_INPUTS, assign_regimes

st.set_page_config(page_title="Regime Radar", page_icon="assets/favicon.png", layout="wide")

REGIMES = {  # colour (r,g,b) and a one-line plain-English meaning for each regime
    "Calm uptrend": ("15,122,90", "Prices drifting up with low volatility."),
    "Choppy / transition": ("112,124,118", "Mixed signals. The market is between moods."),
    "Grinding down": ("91,108,255", "Soft and uneasy: prices slipping, some stress."),
    "High-volatility stress": ("229,0,125", "Big swings and high fear."),
}
BLUE, AMBER = "#0F3D2E", "#5B6CFF"  # Nifty line, second line
DISCLAIMER = "Educational project. Not investment advice. Free data can be wrong or late."

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
:root { --bg:#F2F5F1; --ink:#0E1F18; --mute:#5E6E66; --line:#D5DDD6; --card:#FFFFFF; --green:#0F3D2E; --peri:#5B6CFF; --odd:#E5007D;
  --disp:'Bricolage Grotesque',sans-serif; --body:'Plus Jakarta Sans',sans-serif; --rail:230px; }
html, body, .stApp, button, input { font-family: var(--body); color: var(--ink); }
.stApp { background: var(--bg); }
.stApp::before { content:""; position:fixed; width:520px; height:520px; right:-140px; top:-140px; border-radius:50%; background:var(--peri); opacity:.2; filter:blur(90px); pointer-events:none; z-index:0; }
.stApp::after { content:""; position:fixed; width:420px; height:420px; right:240px; bottom:-200px; border-radius:50%; background:var(--odd); opacity:.08; filter:blur(90px); pointer-events:none; z-index:0; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { position:relative; z-index:1; max-width: 1180px; padding: 2rem 2rem 3rem calc(var(--rail) + 2.4rem); }
h1, h2, h3, h4, .name, .v { font-family: var(--disp); }

/* splash: pure CSS, plays once per page load, then lifts away */
#splash { position:fixed; inset:0; z-index:9999; background:var(--bg); display:grid; place-content:center; text-align:center;
  animation: lift .7s 1.9s cubic-bezier(.7,0,.2,1) forwards; }
#splash .bars { display:flex; gap:8px; align-items:flex-end; height:90px; justify-content:center; }
#splash .bars i { width:14px; border-radius:3px; background:var(--green); animation: bb 1s ease-in-out infinite alternate; }
#splash .bars i:nth-child(2) { background:var(--peri); animation-delay:.1s; } #splash .bars i:nth-child(3) { background:var(--odd); animation-delay:.2s; }
#splash .bars i:nth-child(4) { background:#0F7A5A; animation-delay:.3s; } #splash .bars i:nth-child(5) { animation-delay:.4s; }
#splash .wm { font:800 2.6rem var(--disp); letter-spacing:-.03em; margin-top:1.3rem; animation: wm .9s both; }
#splash .by-splash { margin-top:.9rem; font-size:.95rem; color:var(--mute); letter-spacing:.04em; animation: wm .9s .55s both; }
#splash .by-splash::after { content:""; display:block; height:2px; width:0; margin:.6rem auto 0; background:linear-gradient(90deg,var(--peri),var(--odd)); animation: line 1s .9s cubic-bezier(.2,.8,.2,1) forwards; }
@keyframes line { to { width:140px; } }
@keyframes bb { from { height:14px; } to { height:90px; } } @keyframes wm { from { opacity:0; transform:translateY(14px); } }
@keyframes lift { to { opacity:0; visibility:hidden; transform:scale(1.04); } }

/* left rail: the tab list, pinned to the left edge */
[role="tablist"] { position:fixed; z-index:50; top:0; left:0; bottom:0; width:var(--rail); flex-direction:column; align-items:stretch; gap:.2rem;
  padding:5rem 1.1rem 1rem; background:var(--bg); border-right:1px solid var(--line); border-bottom:none; overflow:visible; }
[role="tablist"]::before { content:"Regime Radar"; position:absolute; top:1.5rem; left:1.2rem; font:700 1.15rem var(--disp); padding-left:2.4rem; line-height:30px;
  background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32' fill='none'%3E%3Ccircle cx='16' cy='16' r='13' stroke='%230F3D2E' stroke-width='2'/%3E%3Ccircle cx='16' cy='16' r='7' stroke='%235B6CFF' stroke-width='2'/%3E%3Cpath d='M16 16 26 8' stroke='%23E5007D' stroke-width='2.4' stroke-linecap='round'/%3E%3Ccircle cx='23' cy='10.5' r='2.4' fill='%23E5007D'/%3E%3C/svg%3E") no-repeat left center / 30px; }
.react-aria-SelectionIndicator, [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display:none !important; }
[role="tab"] { border-radius:10px; padding:.55rem .9rem; height:auto; justify-content:flex-start; color:var(--mute); transition: background .25s, color .25s; }
[role="tab"] p { font-size:.95rem; font-weight:500; }
[role="tab"]:hover { color:var(--ink); background:#E3EAE4; }
[role="tab"][aria-selected="true"] { background:#E3EAE4; color:var(--ink); }
[role="tab"][aria-selected="true"] p { font-weight:600; }
[role="tab"]:focus-visible { outline:2px solid var(--odd); outline-offset:2px; }
[role="tabpanel"] { padding-top:1.2rem; }

/* tab switch: the panel eases in, then each block rises one after another */
@keyframes rise { from { opacity:0; transform: translateY(14px); } to { opacity:1; transform:none; } }
@keyframes slide-fwd { from { opacity:0; transform: translateY(40px); } to { opacity:1; transform:none; } }
[role="tabpanel"] { animation: slide-fwd .55s cubic-bezier(.22,1,.36,1) both; }
:root[data-dir="back"] [role="tabpanel"] { animation-name: slide-fwd; }
.block-container { overflow-x: clip; }
[data-testid="stElementContainer"]:has(iframe[height="0"]) { position:absolute; height:0; overflow:hidden; }
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
[role="tabpanel"] [data-testid="stElementContainer"] { animation: rise .6s cubic-bezier(.2,.8,.2,1) both; }
[role="tabpanel"] [data-testid="stElementContainer"]:nth-child(2) { animation-delay:.08s; }
[role="tabpanel"] [data-testid="stElementContainer"]:nth-child(3) { animation-delay:.16s; }
[role="tabpanel"] [data-testid="stElementContainer"]:nth-child(4) { animation-delay:.24s; }
[role="tabpanel"] [data-testid="stElementContainer"]:nth-child(n+5) { animation-delay:.32s; }
.tile, .step { animation: rise .6s cubic-bezier(.2,.8,.2,1) both; }
.tile:nth-child(2), .step:nth-child(2) { animation-delay:.07s; } .tile:nth-child(3), .step:nth-child(3) { animation-delay:.14s; }
.tile:nth-child(4), .step:nth-child(4) { animation-delay:.21s; } .tile:nth-child(5), .step:nth-child(5) { animation-delay:.28s; }
.tile:nth-child(6), .step:nth-child(6) { animation-delay:.35s; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } #splash { display:none; } }

/* cards */
.glass, [class*="st-key-glass"], [data-testid="stExpander"] { background:var(--card); border:1px solid var(--line); border-radius:14px;
  box-shadow: 0 1px 0 #fff inset, 0 10px 30px -18px rgba(15,61,46,.4); }
[class*="st-key-glass"] { padding:1rem 1.2rem; } [data-testid="stExpander"] details { border:none; } .glass { padding:1.3rem 1.5rem; }

.brand { display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:.8rem; margin-bottom:.4rem; }
.brand h1 { display:none; } .brand p { margin:0; color:var(--mute); font-size:.95rem; }
.chip { display:inline-flex; align-items:center; gap:.5rem; padding:.35rem .85rem; border-radius:99px; font-size:.8rem; background:#fff; border:1px solid var(--line); color:var(--mute); }
.dot { width:8px; height:8px; border-radius:50%; background:#0F7A5A; animation:pulse 2s infinite; }
@keyframes pulse { 0% { box-shadow:0 0 0 0 #0F7A5A; } 70% { box-shadow:0 0 0 9px transparent; } 100% { box-shadow:0 0 0 0 transparent; } }

/* hero */
@property --n { syntax:'<integer>'; inherits:false; initial-value:0; }
.hero { display:flex; justify-content:space-between; align-items:center; gap:2rem; flex-wrap:wrap; padding:1.6rem 1.8rem; }
.hero .lab { font-size:.9rem; color:var(--mute); }
.hero > div:first-child { flex:1 1 380px; min-width:0; }
.hero .name { font-size:clamp(2.4rem,5vw,4.4rem); font-weight:800; letter-spacing:-.035em; line-height:1; margin:.5rem 0 .6rem; color:rgb(var(--c)); }
.hero .sub { font-size:1.1rem; color:var(--ink); max-width:36ch; } .hero .since { color:var(--mute); font-size:.9rem; margin-top:.4rem; }
.gauge { position:relative; width:170px; height:170px; flex:none; } .gauge svg { width:100%; height:100%; transform:rotate(-90deg); }
.gauge circle { fill:none; stroke-width:6; } .gauge .tr { stroke:var(--line); }
.gauge .pg { stroke:rgb(var(--c)); stroke-linecap:round; stroke-dasharray:326.7; stroke-dashoffset:326.7; animation: ring 1.6s .4s cubic-bezier(.2,.8,.2,1) forwards; }
@keyframes ring { to { stroke-dashoffset: var(--off); } }
.gauge .gv { position:absolute; inset:0; display:grid; place-content:center; text-align:center; }
.gauge .gv b { font:700 2.8rem/1 var(--disp); animation: cnt 1.6s .4s cubic-bezier(.2,.8,.2,1) forwards; counter-reset:n var(--n); }
.gauge .gv b::after { content:counter(n); } .gauge .gv small { color:var(--mute); font-size:.85rem; }
@keyframes cnt { to { --n: var(--to); } }

.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:1rem; margin:1rem 0; }
.tile { padding:1.1rem 1.25rem; transition: transform .3s, border-color .3s; } .tile:hover { transform:translateY(-3px); border-color:var(--peri); }
.tile .k { font-size:.85rem; color:var(--mute); } .tile .v { font-size:2.2rem; font-weight:700; letter-spacing:-.02em; margin:.25rem 0; } .tile .t { font-size:.8rem; color:var(--mute); }
.glass ul { margin:.3rem 0 0; padding-left:1.1rem; } .glass li { margin:.4rem 0; }
.note { font-size:.85rem; color:var(--mute); margin-top:.9rem; }

.tw { overflow-x:auto; }
table.bt { width:100%; border-collapse:collapse; font-size:.84rem; font-variant-numeric:tabular-nums; }
.bt th, .bt td { border-width:0 0 1px 0 !important; border-style:solid; border-color:var(--line); white-space:nowrap; }
.bt th { text-align:right; font-weight:600; font-size:.76rem; color:var(--mute); padding:.55rem .45rem; white-space:normal !important; }
.bt td { text-align:right; padding:.6rem .45rem; }
.bt th:first-child, .bt td:first-child { text-align:left; white-space:nowrap; } .bt tr:last-child td { border-bottom:none; }
.bt .pos { color:#0F7A5A; } .bt .neg { color:var(--odd); }
.pill { display:inline-block; padding:.12rem .6rem; border-radius:99px; font-size:.76rem; background:var(--line); }
.bt .pill.pos { background:rgba(15,122,90,.14); color:#0F7A5A; } .bt .pill.neg { background:rgba(229,0,125,.12); color:var(--odd); }
.rd { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:.55rem; }
.caution { margin-top:1rem; padding:.9rem 1.1rem; border-radius:14px; font-size:.9rem; color:var(--ink); background:rgba(229,0,125,.07); border:1px solid var(--odd); }

.steps { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:1rem; }
.step { padding:1.2rem 1.4rem; } .step .n { font:800 2.4rem/1 var(--disp); color:var(--line); }
.step h4 { margin:.3rem 0 .4rem; font-size:1.05rem; } .step p { margin:0; color:var(--mute); font-size:.92rem; }
.foot { text-align:center; margin-top:1.6rem; } .foot .chip { font-size:.78rem; }
.credit { margin-top:1.4rem; font-size:.95rem; color:var(--mute); }
.credit .by { position:relative; font-weight:700; color:var(--green); text-decoration:none; background:linear-gradient(90deg,var(--green),var(--peri),var(--odd),var(--green)); background-size:300% 100%;
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; animation: sheen 6s linear infinite; }
.credit .by::after { content:""; position:absolute; left:0; right:0; bottom:-3px; height:2px; background:var(--odd); transform:scaleX(0); transform-origin:left; transition:transform .4s cubic-bezier(.2,.8,.2,1); }
.credit .by:hover::after, .credit .by:focus-visible::after { transform:scaleX(1); } .credit .by:focus-visible { outline:2px solid var(--odd); outline-offset:3px; }
@keyframes sheen { to { background-position:-300% 0; } }
.social { display:flex; gap:1.4rem; justify-content:center; flex-wrap:wrap; margin-top:.7rem; font-size:.88rem; }
.social a { color:var(--mute); text-decoration:none; border-bottom:1px solid var(--line); padding-bottom:1px; transition:color .25s, border-color .25s; }
.social a:hover, .social a:focus-visible { color:var(--ink); border-color:var(--peri); outline:none; }
@media (max-width: 820px) {
  .block-container { padding: 4.2rem 1rem 3rem; }
  [role="tablist"] { top:0; bottom:auto; width:100%; flex-direction:row; padding:.5rem .6rem; border-right:none; border-bottom:1px solid var(--line); overflow-x:auto; }
  [role="tablist"]::before { display:none; }
}
</style>
"""


def html(s: str):
    """st.markdown treats indented lines as code, so flatten the markup to one line."""
    st.markdown(" ".join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


def footer():
    html(f'''<div class="foot"><span class="chip">{DISCLAIMER}</span>
<div class="credit">Built by <a class="by" href="https://github.com/iamnikhil-adev" target="_blank" rel="noopener">Nikhil Chandwani</a></div>
<div class="social"><a href="https://www.linkedin.com/in/nikhil-chandwani/" target="_blank" rel="noopener">LinkedIn</a>
<a href="https://www.instagram.com/i.am.nikhil._/" target="_blank" rel="noopener">Instagram</a>
<a href="mailto:chandwani.n.m@gmail.com">chandwani.n.m@gmail.com</a></div></div>''')


@st.cache_data
def load():
    df = assign_regimes(build_features())
    return df, backtest(df), backtest(df, out_of_sample=False)


def explain(df: pd.DataFrame) -> list[str]:
    """Plain-English sentences from today's numbers, ranked against the last 10 years."""
    now, past = df.iloc[-1], df.iloc[-2520:]
    pct = lambda col: (past[col] <= now[col]).mean()
    p = pct("vol_20")
    out = [f"Volatility is higher than on {p:.0%} of days in the last 10 years." if p > 0.5
           else f"Volatility is lower than on {1 - p:.0%} of days in the last 10 years."]
    high = f"sits {abs(now.dd_60):.1%} below its 60-day high." if now.dd_60 < -0.0005 else "is at its 60-day high."
    out.append(f"Nifty moved {now.ret_20:+.1%} over the last 20 trading days and {high}")
    out.append(f"India VIX (the market's fear gauge) is {now.vix:.1f}, higher than on {pct('vix'):.0%} of days in the last 10 years.")
    out.append(f"The rupee {'weakened' if now.inr_20 > 0 else 'strengthened'} {abs(now.inr_20):.1%} against the dollar over 20 days.")
    return out


def style_fig(fig: go.Figure, height: int) -> go.Figure:
    """Transparent chart so the white card shows through."""
    fig.update_layout(height=height, template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Plus Jakarta Sans, sans-serif", color="#5E6E66"), margin=dict(t=10, l=10, r=10, b=10),
                      legend=dict(orientation="h", y=1.1, bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor="#0E1F18", font_color="#F2F5F1", bordercolor="#0E1F18"))
    fig.update_xaxes(gridcolor="#E3EAE4", zeroline=False)
    fig.update_yaxes(gridcolor="#E3EAE4", zeroline=False)
    return fig


def backtest_table(t: pd.DataFrame) -> str:
    pct = lambda v: f"{v:+.2%}"
    cls = lambda v: "pos" if v > 0 else "neg"
    rows = ""
    for r in t.itertuples():
        clear = r.ci_lo > 0 or r.ci_hi < 0
        rows += (f'<tr><td><span class="rd" style="background:rgb({REGIMES[r.regime][0]})"></span>{r.regime}</td>'
                 f'<td>{r.horizon} days</td><td>{r.n}</td><td>{pct(r.mean)}</td><td>{pct(r.median)}</td>'
                 f'<td>{r.hit_rate:.1%}</td><td>{pct(r.base_mean)}</td><td class="{cls(r.diff)}">{pct(r.diff)}</td>'
                 f'<td>{pct(r.ci_lo)} to {pct(r.ci_hi)}</td>'
                 f'<td><span class="pill {cls(r.diff) if clear else ""}">{"yes" if clear else "no"}</span></td></tr>')
    head = "".join(f"<th>{h}</th>" for h in ["Regime", "Looking ahead", "Days", "Avg return", "Median", "Share up",
                                             "All-days avg", "Difference", "90% interval", "Clear of zero?"])
    return f'<div class="tw"><table class="bt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


html(CSS)
html('<div id="splash"><div><div class="bars"><i></i><i></i><i></i><i></i><i></i></div><div class="wm">Regime Radar</div><div class="by-splash">Built by Nikhil Chandwani</div></div></div>')
# Streamlit has no tab-change hook: remember which way the user clicked so CSS can slide left or right.
# shortcut: needs a same-origin component iframe (true on localhost and Streamlit Cloud), else it just slides one way.
components.html("""<script>
const p = window.parent, d = p.document;
if (!p.__rrDir) { p.__rrDir = true;
  d.addEventListener('click', e => {
    const t = e.target.closest('[role=tab]'); if (!t) return;
    const tabs = [...d.querySelectorAll('[role=tab]')];
    d.documentElement.dataset.dir = tabs.indexOf(t) < tabs.findIndex(x => x.getAttribute('aria-selected') === 'true') ? 'back' : 'fwd';
  }, true);
}
</script>""", height=0)
df, oos, ins = load()
last = df.iloc[-1]
rgb, meaning = REGIMES[last.regime]

html(f"""<div class="brand"><div><h1>Regime Radar</h1>
<p>What kind of market are we in today? A daily read of Indian and global market data.</p></div>
<span class="chip"><span class="dot"></span>Data from {last.date:%d %b %Y}</span></div>""")
tab_today, tab_hist, tab_corr, tab_bt, tab_method = st.tabs(["Today", "History", "Correlations", "Backtest", "Method & limits"])

with tab_today:
    run = (df["regime"] != df["regime"].shift()).cumsum()
    since = df.loc[run == run.iloc[-1], "date"].iloc[0]
    off = 326.7 * (1 - last.prob)
    html(f"""<div class="glass hero" style="--c:{rgb}"><div><div class="lab">What kind of market are we in today?</div>
<div class="name">{last.regime}</div><div class="sub">{meaning}</div>
<div class="since">In this regime since {since:%d %b %Y}</div></div>
<div class="gauge" style="--off:{off:.1f};--to:{last.prob * 100:.0f}"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="52" class="tr"/><circle cx="60" cy="60" r="52" class="pg"/></svg>
<div class="gv"><b></b><small>% sure</small></div></div></div>""")

    typical = df[(df["regime"] == last.regime) & (df["date"] <= TRAIN_END)][MODEL_INPUTS].mean()
    labels = {"ret_20": "Nifty 20-day return", "vol_20": "Volatility (annualised)", "dd_60": "Drop from 60-day high",
              "vix": "India VIX", "inr_20": "USD/INR 20-day change", "corr_60_nifty_inr": "Nifty / USD-INR correlation"}
    fmt = lambda c, v: f"{v:.1%}" if c in {"ret_20", "vol_20", "dd_60", "inr_20"} else f"{v:.2f}"
    tiles = "".join(f'<div class="glass tile"><div class="k">{labels[c]}</div><div class="v">{fmt(c, last[c])}</div>'
                    f'<div class="t">Typical for this regime (2010-2018): {fmt(c, typical[c])}</div></div>' for c in MODEL_INPUTS)
    html(f'<div class="grid">{tiles}</div>')

    items = "".join(f"<li>{line}</li>" for line in explain(df))
    html(f"""<div class="glass"><b>In plain English</b><ul>{items}</ul>
<div class="note">A regime name describes the average of its group. Today can differ from that average, so check the numbers above.</div></div>""")
    footer()

with tab_hist:
    fig = go.Figure(go.Scatter(x=df["date"], y=df["nifty"], line=dict(color=BLUE, width=2), name="Nifty 50"))
    run = (df["regime"] != df["regime"].shift()).cumsum()
    # one list assigned at once: add_vrect in a loop is very slow for hundreds of bands
    fig.update_layout(shapes=[dict(type="rect", xref="x", yref="paper", x0=g["date"].iloc[0], x1=g["date"].iloc[-1], y0=0, y1=1,
                                   fillcolor=f"rgba({REGIMES[g['regime'].iloc[0]][0]},0.2)", line_width=0, layer="below")
                              for _, g in df.groupby(run)])
    for name, (c, _) in REGIMES.items():  # legend entries for the shading
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=12, color=f"rgb({c})"), name=name))
    style_fig(fig, 540).update_layout(yaxis_title="Nifty 50 (index level)")
    fig.update_xaxes(rangeslider=dict(visible=True, bgcolor="#E3EAE4", thickness=0.07))
    with st.container(key="glass_hist"):
        st.plotly_chart(fig, use_container_width=True)
    html('<div class="note">Shading shows which regime each day was assigned. The model learned from days up to 2018; from 2019 on it had not seen them.</div>')
    footer()

with tab_corr:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df["corr_60_nifty_inr"], name="Nifty vs USD/INR", line=dict(color=BLUE, width=2)))
    fig.add_trace(go.Scatter(x=df["date"], y=df["corr_60_nifty_sp"], name="Nifty vs S&P 500", line=dict(color=AMBER, width=2)))
    fig.add_hline(y=0, line_dash="dot", line_color="#5E6E66")
    style_fig(fig, 460).update_layout(yaxis=dict(title="60-day correlation", range=[-1, 1]))
    with st.container(key="glass_corr"):
        st.plotly_chart(fig, use_container_width=True)
    html("""<div class="glass"><b>How to read this</b><ul>
<li>Correlation says how closely two markets move together over the last 60 trading days: +1 means in step, 0 means unrelated, -1 means opposite.</li>
<li>A line rising toward +1 means markets are moving as one, which usually means less diversification.</li>
<li>A negative Nifty vs USD/INR value means the rupee tends to weaken when Nifty falls.</li></ul></div>""")
    footer()

with tab_bt:
    html(f"""<div class="glass"><b>Out of sample: what happened after each regime</b>
<div class="note" style="margin:.3rem 0 .9rem">Only days after {TRAIN_END}, which the model did not use to learn. Each row compares the average Nifty return over the next 5 or 20 trading days with the average over all days.</div>
{backtest_table(oos)}</div>""")
    html("""<div class="caution"><b>Caution.</b> Neighbouring days share most of their forward window, so they are not independent and the intervals
are too narrow. "Clear of zero" means the pattern held in this period, not that it will repeat.</div>""")
    st.write("")
    with st.expander("In-sample results (optimistic: the model was built on these days)"):
        html(backtest_table(ins))
    footer()

with tab_method:
    steps = [
        ("Data", "Daily closing prices from Yahoo Finance (Nifty 50, S&P 500, India VIX, gold, oil, USD/INR and more), refreshed every weekday. USD/INR is cross-checked against European Central Bank rates (Frankfurter)."),
        ("SQL features", "DuckDB window functions turn prices into 8 numbers per day (20-day return, volatility, drop from the 60-day high, VIX, rupee change, rolling correlations, gold). Each day only uses data up to that day."),
        ("Model", f"A Gaussian mixture groups days into 4 regimes by their feature values. It learned from 2010 to {TRAIN_END[:4]} only."),
        ("Naming", 'Names come from each group\'s averages by fixed rules (most volatile = "High-volatility stress", and so on), not from random group numbers.'),
        ("Backtest", f"For days after {TRAIN_END[:4]}, we measure Nifty's return over the next 5 and 20 trading days per regime and compare with all days, with bootstrap intervals."),
        ("Limits", "The model is fitted once and not retrained. Regimes are labels for the past and say little about the future. Free data can be wrong or late. Results are from one market over one period."),
    ]
    cards = "".join(f'<div class="glass step"><div class="n">{i:02d}</div><h4>{t}</h4><p>{d}</p></div>' for i, (t, d) in enumerate(steps, 1))
    html(f'<div class="steps">{cards}</div>')
    html('<div class="note" style="text-align:center">Sources: Yahoo Finance via yfinance; ECB rates via Frankfurter.</div>')
    footer()
