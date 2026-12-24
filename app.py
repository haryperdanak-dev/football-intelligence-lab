"""Football Intelligence Lab — V1.1 Match Comparison Dashboard.

Event-based analysis on StatsBomb Open Data. Not frame-level tracking.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from statsbombpy import sb

# ---------- Design tokens ----------
BG = "#0A1220"
CARD = "#111C2E"
BORDER = "#1F2E45"
TEXT = "#E8EEF5"
MUTED = "#8A9BB3"
HOME = "#2EE59D"   # green
AWAY = "#FF9F43"   # orange
PITCH = "#0F2A22"
LINE = "#3E6B5C"
ON_TARGET = {"Goal", "Saved", "Saved To Post"}

st.set_page_config(page_title="Football Intelligence Lab", page_icon="⚽", layout="wide")

st.markdown(f"""
<style>
@import url('https://<scrubbed-url-domain>/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #12324A 0%, {BG} 55%); color: {TEXT}; }}
.block-container {{ padding-top: 2rem; max-width: 1280px; }}
#MainMenu, footer {{ visibility: hidden; }}
.hero-kicker {{ color: {HOME}; font-size: .78rem; letter-spacing: .18em; font-weight: 700; text-transform: uppercase; }}
.hero-title {{ font-size: 2.4rem; font-weight: 800; letter-spacing: -.03em; margin: .1rem 0 .2rem; }}
.hero-sub {{ color: {MUTED}; font-size: .95rem; }}
.score-card {{ background: linear-gradient(135deg, {CARD} 0%, #0D2236 100%); border: 1px solid {BORDER};
  border-radius: 20px; padding: 26px 30px; margin: 10px 0 6px; box-shadow: 0 10px 30px rgba(0,0,0,.25); }}
.score-grid {{ display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 16px; }}
.team {{ font-size: 1.35rem; font-weight: 700; }}
.team.home {{ text-align: right; }} .team.away {{ text-align: left; }}
.dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin: 0 8px; vertical-align: middle; }}
.score {{ font-size: 3rem; font-weight: 800; letter-spacing: .04em; padding: 0 18px; }}
.meta {{ text-align:center; color:{MUTED}; font-size:.85rem; margin-top: 10px; }}
.kpi {{ background:{CARD}; border:1px solid {BORDER}; border-radius:16px; padding:16px 18px; height: 100%; }}
.kpi-label {{ color:{MUTED}; font-size:.78rem; text-transform:uppercase; letter-spacing:.08em; font-weight:600; }}
.kpi-row {{ display:flex; justify-content:space-between; align-items:baseline; margin-top:8px; }}
.kpi-val {{ font-size:1.6rem; font-weight:800; }}
.kpi-help {{ color:{MUTED}; font-size:.75rem; margin-top:6px; }}
.insight {{ background:{CARD}; border:1px solid {BORDER}; border-left:4px solid {HOME}; border-radius:12px;
  padding:14px 16px; margin-bottom:10px; font-size:.95rem; line-height:1.5; }}
.section {{ font-size:1.15rem; font-weight:700; margin: 1.6rem 0 .3rem; }}
.caption {{ color:{MUTED}; font-size:.82rem; margin-bottom: .6rem; }}
div[data-baseweb="select"] > div {{ background:{CARD}; border-color:{BORDER}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ background:{CARD}; border-radius:10px 10px 0 0; padding: 8px 16px; }}
</style>
""", unsafe_allow_html=True)


# ---------- Data ----------
@st.cache_data(ttl=86400, show_spinner=False)
def load_competitions():
    return sb.competitions()

@st.cache_data(ttl=86400, show_spinner=False)
def load_matches(cid, sid):
    return sb.matches(competition_id=int(cid), season_id=int(sid))

@st.cache_data(ttl=86400, show_spinner="Memuat event pertandingan…")
def load_events(mid):
    return sb.events(match_id=int(mid))


def col(df, name, default=np.nan):
    return df[name] if name in df.columns else pd.Series(default, index=df.index)


def prepare_shots(ev):
    """Shots in regular + extra time only (penalty shoot-out excluded)."""
    s = ev[(ev["type"] == "Shot") & (col(ev, "period", 1) < 5)].copy()
    s["xg"] = pd.to_numeric(col(s, "shot_statsbomb_xg", 0), errors="coerce").fillna(0)
    s["outcome"] = col(s, "shot_outcome", "Unknown").fillna("Unknown")
    s["is_goal"] = s["outcome"].eq("Goal")
    s["on_target"] = s["outcome"].isin(ON_TARGET)
    s["x"] = col(s, "location").apply(lambda v: v[0] if isinstance(v, (list, tuple)) and len(v) >= 2 else np.nan)
    s["y"] = col(s, "location").apply(lambda v: v[1] if isinstance(v, (list, tuple)) and len(v) >= 2 else np.nan)
    s["t"] = col(s, "minute", 0).fillna(0) + col(s, "second", 0).fillna(0) / 60
    return s


def team_metrics(ev, shots, team):
    sh = shots[shots["team"] == team]
    passes = ev[(ev["type"] == "Pass") & (ev["team"] == team)]
    complete = col(passes, "pass_outcome").isna().sum()
    n_sh = len(sh)
    return {
        "shots": n_sh,
        "on_target": int(sh["on_target"].sum()),
        "xg": float(sh["xg"].sum()),
        "goals_open": int(sh["is_goal"].sum()),
        "xg_per_shot": float(sh["xg"].sum() / n_sh) if n_sh else 0.0,
        "big_chances": int((sh["xg"] >= 0.3).sum()),
        "passes": len(passes),
        "pass_acc": float(100 * complete / len(passes)) if len(passes) else 0.0,
    }


# ---------- Charts ----------
def base_layout(fig, height):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT, family="Inter"),
                      height=height, margin=dict(l=10, r=10, t=30, b=10),
                      hoverlabel=dict(bgcolor=CARD, bordercolor=BORDER, font_color=TEXT))
    return fig


def comparison_bars(a, b, home, away):
    rows = [("Tembakan", "shots", "{:.0f}"), ("Tepat sasaran", "on_target", "{:.0f}"), ("Expected goals (xG)", "xg", "{:.2f}"),
            ("xG per tembakan", "xg_per_shot", "{:.2f}"), ("Peluang besar (xG ≥ 0.3)", "big_chances", "{:.0f}"),
            ("Jumlah passing", "passes", "{:.0f}"), ("Akurasi passing (%)", "pass_acc", "{:.1f}")]
    labels = [r[0] for r in rows][::-1]
    fig = go.Figure()
    ha, aw, ht, at = [], [], [], []
    for _, k, f in rows[::-1]:
        tot = a[k] + b[k]
        sa = 50.0 if tot == 0 else 100 * a[k] / tot
        ha.append(-sa); aw.append(100 - sa); ht.append(f.format(a[k])); at.append(f.format(b[k]))
    fig.add_trace(go.Bar(y=labels, x=ha, orientation="h", name=home, marker=dict(color=HOME, cornerradius=6),
                         text=ht, textposition="inside", insidetextanchor="start", textfont=dict(color="#05140D", size=13),
                         customdata=ht, hovertemplate=f"<b>{home}</b> · %{{y}}: %{{customdata}}<extra></extra>"))
    fig.add_trace(go.Bar(y=labels, x=aw, orientation="h", name=away, marker=dict(color=AWAY, cornerradius=6),
                         text=at, textposition="inside", insidetextanchor="end", textfont=dict(color="#1E0F00", size=13),
                         customdata=at, hovertemplate=f"<b>{away}</b> · %{{y}}: %{{customdata}}<extra></extra>"))
    fig.update_layout(barmode="relative", bargap=0.35, showlegend=False,
                      xaxis=dict(range=[-100, 100], visible=False), yaxis=dict(tickfont=dict(size=13, color=TEXT), automargin=True))
    fig.add_vline(x=0, line_color=BORDER, line_width=2)
    return base_layout(fig, 400)


def draw_pitch(fig):
    L = dict(color=LINE, width=1.6)
    shapes = [
        dict(type="rect", x0=0, y0=0, x1=120, y1=80, line=L, fillcolor=PITCH, layer="below"),
        dict(type="line", x0=60, y0=0, x1=60, y1=80, line=L),
        dict(type="circle", x0=50, y0=30, x1=70, y1=50, line=L),
        dict(type="rect", x0=0, y0=18, x1=18, y1=62, line=L), dict(type="rect", x0=102, y0=18, x1=120, y1=62, line=L),
        dict(type="rect", x0=0, y0=30, x1=6, y1=50, line=L), dict(type="rect", x0=114, y0=30, x1=120, y1=50, line=L),
        dict(type="rect", x0=-2, y0=36, x1=0, y1=44, line=L), dict(type="rect", x0=120, y0=36, x1=122, y1=44, line=L),
    ]
    # alternating grass stripes
    for i in range(0, 120, 12):
        if (i // 12) % 2 == 0:
            shapes.insert(1, dict(type="rect", x0=i, y0=0, x1=i + 12, y1=80, line=dict(width=0), fillcolor="rgba(255,255,255,0.025)", layer="below"))
    fig.update_layout(shapes=shapes,
                      xaxis=dict(range=[-4, 124], visible=False, fixedrange=True),
                      yaxis=dict(range=[82, -2], visible=False, scaleanchor="x", fixedrange=True))
    return fig


def shot_map(shots, home, away):
    fig = draw_pitch(go.Figure())
    for team, color, mirror in [(home, HOME, False), (away, AWAY, True)]:
        s = shots[(shots["team"] == team) & shots["x"].notna()].copy()
        if mirror:  # away attacks right-to-left so both teams share one pitch
            s["x"], s["y"] = 120 - s["x"], 80 - s["y"]
        for is_goal in (False, True):
            d = s[s["is_goal"] == is_goal]
            if d.empty:
                continue
            fig.add_trace(go.Scatter(
                x=d["x"], y=d["y"], mode="markers",
                name=f"{team} · {'Gol' if is_goal else 'Tembakan'}",
                marker=dict(size=8 + 40 * np.sqrt(d["xg"]), color=color if is_goal else "rgba(0,0,0,0)",
                            symbol="star" if is_goal else "circle", opacity=.95,
                            line=dict(color=color, width=2 if not is_goal else 1)),
                customdata=np.stack([col(d, "player", "—").fillna("—"), d["minute"], d["xg"], d["outcome"],
                                     col(d, "shot_body_part", "—").fillna("—")], axis=-1),
                hovertemplate="<b>%{customdata[0]}</b><br>Menit %{customdata[1]}'<br>xG %{customdata[2]:.2f}"
                              "<br>Hasil: %{customdata[3]}<br>Bagian tubuh: %{customdata[4]}<extra></extra>"))
    fig.add_annotation(x=30, y=-1, text=f"◀ {away} menyerang", showarrow=False, font=dict(color=AWAY, size=12))
    fig.add_annotation(x=90, y=-1, text=f"{home} menyerang ▶", showarrow=False, font=dict(color=HOME, size=12))
    fig.update_layout(legend=dict(orientation="h", y=-0.04, x=0.5, xanchor="center", font=dict(size=11)))
    return base_layout(fig, 560)


def xg_timeline(shots, home, away):
    fig = go.Figure()
    end = max(90, float(shots["t"].max()) if len(shots) else 90)
    for team, color in [(home, HOME), (away, AWAY)]:
        s = shots[shots["team"] == team].sort_values("t")
        x = [0] + s["t"].tolist() + [end]
        y = [0] + s["xg"].cumsum().tolist()
        y = y + [y[-1]]
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=color, width=3, shape="hv"), name=team,
                                 hovertemplate=f"<b>{team}</b><br>Menit %{{x:.0f}}'<br>Kumulatif xG %{{y:.2f}}<extra></extra>"))
        g = s[s["is_goal"]]
        if not g.empty:
            gy = s["xg"].cumsum()[s["is_goal"]]
            fig.add_trace(go.Scatter(x=g["t"], y=gy, mode="markers+text", marker=dict(symbol="star", size=16, color=color, line=dict(color=BG, width=1)),
                                     text=["⚽ " + str(p).split(" ")[-1] for p in col(g, "player", "").fillna("")], textposition="top center",
                                     textfont=dict(color=TEXT, size=11), showlegend=False,
                                     hovertemplate=f"<b>GOL {team}</b><br>Menit %{{x:.0f}}'<extra></extra>"))
    for m in (45, 90):
        fig.add_vline(x=m, line_dash="dot", line_color=BORDER)
    fig.update_layout(xaxis=dict(title="Menit", gridcolor=BORDER, zeroline=False, range=[0, end + 1]),
                      yaxis=dict(title="xG kumulatif", gridcolor=BORDER, zeroline=False, automargin=True),
                      legend=dict(orientation="h", y=1.12, x=0))
    return base_layout(fig, 420)


def insights(a, b, home, away, hs, as_):
    out = []
    xa, xb = a["xg"], b["xg"]
    better = home if xa > xb else away
    if abs(xa - xb) >= 0.3:
        out.append(f"<b>{better}</b> menciptakan peluang lebih berkualitas: xG <b>{max(xa, xb):.2f}</b> vs <b>{min(xa, xb):.2f}</b>.")
    else:
        out.append(f"Kualitas peluang relatif seimbang: xG <b>{xa:.2f}</b> vs <b>{xb:.2f}</b>.")
    if hs is not None and as_ is not None:
        winner = home if hs > as_ else away if as_ > hs else None
        if winner and abs(xa - xb) >= 0.3 and winner != better:
            out.append(f"Hasil berlawanan dengan xG: <b>{winner}</b> menang meski kalah kualitas peluang — indikasi finishing efisien atau performa kiper lawan.")
    if a["shots"] and b["shots"]:
        more = home if a["shots"] > b["shots"] else away
        sharper = home if a["xg_per_shot"] > b["xg_per_shot"] else away
        if a["shots"] != b["shots"] and more != sharper:
            out.append(f"<b>{more}</b> menembak lebih sering, tetapi <b>{sharper}</b> menembak dari posisi lebih berbahaya "
                       f"(xG/tembakan {max(a['xg_per_shot'], b['xg_per_shot']):.2f} vs {min(a['xg_per_shot'], b['xg_per_shot']):.2f}).")
    for team, m in [(home, a), (away, b)]:
        diff = m["goals_open"] - m["xg"]
        if abs(diff) >= 0.7:
            word = "di atas" if diff > 0 else "di bawah"
            out.append(f"Finishing <b>{team}</b> {word} ekspektasi: {m['goals_open']} gol dari xG {m['xg']:.2f} ({diff:+.2f}).")
    if abs(a["passes"] - b["passes"]) >= 100:
        more = home if a["passes"] > b["passes"] else away
        out.append(f"<b>{more}</b> lebih banyak memegang inisiatif lewat passing ({max(a['passes'], b['passes'])} vs {min(a['passes'], b['passes'])}).")
    return out


# ---------- UI ----------
st.markdown('<div class="hero-kicker">Football Intelligence Lab · v1.1</div>'
            '<div class="hero-title">Match Intelligence Dashboard</div>'
            '<div class="hero-sub">Pahami cerita pertandingan dalam 30 detik — kualitas peluang, lokasi tembakan, dan alur momentum.</div>',
            unsafe_allow_html=True)
st.write("")

try:
    comps = load_competitions().copy()
except Exception as e:
    st.error("Gagal memuat daftar kompetisi dari StatsBomb Open Data. Coba refresh beberapa saat lagi.")
    with st.expander("Detail teknis"):
        st.code(str(e))
    st.stop()

comps["label"] = comps["competition_name"].astype(str) + " · " + comps["season_name"].astype(str)
comps = comps.sort_values(["competition_name", "season_name"], ascending=[True, False]).reset_index(drop=True)
default_idx = int(comps.index[comps["label"].eq("Champions League · 2018/2019")][0]) if comps["label"].eq("Champions League · 2018/2019").any() else 0

c1, c2 = st.columns([1, 1.4])
with c1:
    ci = st.selectbox("🏆 Kompetisi & musim", range(len(comps)), index=default_idx, format_func=lambda i: comps.loc[i, "label"])
comp = comps.loc[ci]
try:
    games = load_matches(comp["competition_id"], comp["season_id"]).copy()
except Exception as e:
    st.error("Gagal memuat daftar pertandingan."); st.code(str(e)); st.stop()
if games.empty:
    st.warning("Belum ada pertandingan untuk kompetisi ini."); st.stop()
games = games.sort_values("match_date", ascending=False).reset_index(drop=True)
games["label"] = games["match_date"].astype(str) + "  ·  " + games["home_team"].astype(str) + " vs " + games["away_team"].astype(str)
with c2:
    gi = st.selectbox("📅 Pertandingan", range(len(games)), format_func=lambda i: games.loc[i, "label"])
g = games.loc[gi]
home, away = str(g["home_team"]), str(g["away_team"])

try:
    ev = load_events(g["match_id"])
except Exception as e:
    st.error("Gagal memuat event pertandingan."); st.code(str(e)); st.stop()
if ev.empty:
    st.warning("Data event untuk pertandingan ini kosong."); st.stop()

shots = prepare_shots(ev)
a, b = team_metrics(ev, shots, home), team_metrics(ev, shots, away)
hs = int(g["home_score"]) if pd.notna(g.get("home_score")) else None
as_ = int(g["away_score"]) if pd.notna(g.get("away_score")) else None
stadium = g.get("stadium") if isinstance(g.get("stadium"), str) else ""
stage = g.get("competition_stage") if isinstance(g.get("competition_stage"), str) else ""
meta = " · ".join([x for x in [str(g["match_date"]), comp["label"], stage, stadium] if x])

# Scoreboard
st.markdown(f"""
<div class="score-card">
  <div class="score-grid">
    <div class="team home">{home}<span class="dot" style="background:{HOME}"></span></div>
    <div class="score">{hs if hs is not None else '–'} : {as_ if as_ is not None else '–'}</div>
    <div class="team away"><span class="dot" style="background:{AWAY}"></span>{away}</div>
  </div>
  <div class="meta">{meta}</div>
</div>""", unsafe_allow_html=True)

# KPI cards
def kpi(label, va, vb, fmt, help_):
    return (f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-row">'
            f'<span class="kpi-val" style="color:{HOME}">{fmt.format(va)}</span>'
            f'<span class="kpi-val" style="color:{AWAY}">{fmt.format(vb)}</span></div>'
            f'<div class="kpi-help">{help_}</div></div>')

k = st.columns(4)
k[0].markdown(kpi("Expected goals", a["xg"], b["xg"], "{:.2f}", "Kualitas total peluang"), unsafe_allow_html=True)
k[1].markdown(kpi("Tembakan", a["shots"], b["shots"], "{:.0f}", "Tidak termasuk adu penalti"), unsafe_allow_html=True)
k[2].markdown(kpi("Tepat sasaran", a["on_target"], b["on_target"], "{:.0f}", "Gol + diselamatkan kiper"), unsafe_allow_html=True)
k[3].markdown(kpi("Akurasi passing", a["pass_acc"], b["pass_acc"], "{:.0f}%", "Passing tanpa outcome gagal"), unsafe_allow_html=True)

# Insights
st.markdown('<div class="section">🧠 Match insights</div><div class="caption">Dihasilkan otomatis dari aturan berbasis data — bukan opini.</div>', unsafe_allow_html=True)
for line in insights(a, b, home, away, hs, as_):
    st.markdown(f'<div class="insight">{line}</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["📊 Perbandingan", "🎯 Shot map", "📈 Alur xG", "👤 Pemain"])
cfg = {"displayModeBar": False}
with tab1:
    st.markdown(f'<div class="caption">Panjang bar = porsi masing-masing tim dari total kedua tim. '
                f'<span style="color:{HOME}">■ {home}</span> &nbsp; <span style="color:{AWAY}">■ {away}</span></div>', unsafe_allow_html=True)
    st.plotly_chart(comparison_bars(a, b, home, away), width="stretch", config=cfg)
with tab2:
    st.markdown('<div class="caption">Ukuran lingkaran = nilai xG (makin besar makin berbahaya). ★ = gol. Arahkan kursor untuk detail.</div>', unsafe_allow_html=True)
    st.plotly_chart(shot_map(shots, home, away), width="stretch", config=cfg)
with tab3:
    st.markdown('<div class="caption">Garis naik setiap ada tembakan, sebesar nilai xG-nya. Tim yang garisnya lebih tinggi menciptakan peluang lebih baik.</div>', unsafe_allow_html=True)
    st.plotly_chart(xg_timeline(shots, home, away), width="stretch", config=cfg)
with tab4:
    if shots.empty:
        st.info("Tidak ada data tembakan.")
    else:
        p = (shots.assign(player=col(shots, "player", "—").fillna("—"))
             .groupby(["team", "player"], as_index=False)
             .agg(Tembakan=("xg", "size"), Gol=("is_goal", "sum"), xG=("xg", "sum"), Tepat_sasaran=("on_target", "sum"))
             .sort_values("xG", ascending=False).rename(columns={"team": "Tim", "player": "Pemain", "Tepat_sasaran": "Tepat sasaran"}))
        st.dataframe(p, hide_index=True, width="stretch",
                     column_config={"xG": st.column_config.ProgressColumn("xG", format="%.2f", min_value=0, max_value=float(max(p["xG"].max(), 0.01)))})

st.markdown(f'<div class="caption" style="margin-top:2rem">Data: StatsBomb Open Data (event data, bukan tracking per frame). '
            f'xG = model StatsBomb. Adu penalti dikecualikan dari statistik tembakan. Proyek portfolio non-komersial.</div>', unsafe_allow_html=True)
