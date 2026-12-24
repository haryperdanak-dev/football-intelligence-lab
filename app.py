"""Football Intelligence Lab — v1.2 Match Intelligence Dashboard.

Event-based analysis on StatsBomb Open Data (not frame-level tracking).
"""
import html
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from statsbombpy import sb

# ---------- Design tokens ----------
BG, CARD, CARD2, BORDER = "#070F1C", "#0F1A2B", "#13223A", "#1E2F4A"
TEXT, MUTED = "#EEF3F9", "#8FA1BA"
HOME, AWAY = "#2EE59D", "#FF9F43"
PITCH, LINE = "#0E2A21", "#3A6A59"
FONT = "Poppins, sans-serif"
ON_TARGET = {"Goal", "Saved", "Saved To Post"}
OUTCOME_ID = {"Goal": "Gol", "Saved": "Diselamatkan kiper", "Saved To Post": "Diselamatkan (kena tiang)",
              "Saved Off Target": "Diselamatkan (melenceng)", "Off T": "Melenceng", "Blocked": "Diblok",
              "Wayward": "Melebar jauh", "Post": "Kena tiang", "Unknown": "—"}

st.set_page_config(page_title="Football Intelligence Lab", page_icon="⚽", layout="wide")

st.markdown(f"""<style>
@import url('https://<scrubbed-url-domain>/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');
html, body, .stApp, [class*="css"], button, input, select, textarea, [data-testid="stMarkdownContainer"] * {{ font-family: {FONT} !important; }}
.stApp {{ background: radial-gradient(900px 500px at 0% -5%, rgba(46,229,157,.10), transparent 60%),
  radial-gradient(900px 500px at 100% 0%, rgba(255,159,67,.08), transparent 60%), {BG}; color:{TEXT}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1240px; }}
#MainMenu, footer, header [data-testid="stToolbar"] {{ visibility: hidden; }}
@keyframes fadeUp {{ from {{opacity:0; transform: translateY(14px);}} to {{opacity:1; transform:none;}} }}
@keyframes pop {{ 0% {{transform: scale(.6); opacity:0}} 70% {{transform: scale(1.08)}} 100% {{transform: scale(1); opacity:1}} }}
@keyframes grow {{ from {{ width: 0; }} }}
@keyframes roll {{ 0% {{ transform: translateX(-6px) rotate(0) }} 50% {{ transform: translateX(6px) rotate(180deg) }} 100% {{ transform: translateX(-6px) rotate(360deg) }} }}
.fu {{ animation: fadeUp .6s ease both; }}
.d1 {{ animation-delay:.08s }} .d2 {{ animation-delay:.16s }} .d3 {{ animation-delay:.24s }} .d4 {{ animation-delay:.32s }} .d5 {{ animation-delay:.40s }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
.hero {{ display:flex; align-items:center; gap:16px; margin-bottom:.4rem; }}
.hero .ball {{ font-size:2.2rem; animation: roll 3.5s ease-in-out infinite; display:inline-block; }}
.kicker {{ color:{HOME}; font-size:.72rem; letter-spacing:.2em; font-weight:600; text-transform:uppercase; }}
.title {{ font-size:2.1rem; font-weight:800; letter-spacing:-.02em; line-height:1.15;
  background: linear-gradient(90deg, #fff, #BFFBE4 60%, #FFD8B0); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
.sub {{ color:{MUTED}; font-size:.92rem; font-weight:300; }}
.score-card {{ position:relative; overflow:hidden; background: linear-gradient(135deg, {CARD2}, {CARD}); border:1px solid {BORDER};
  border-radius:24px; padding:26px 24px 20px; margin:14px 0 8px; box-shadow:0 20px 50px rgba(0,0,0,.35); }}
.score-card:before {{ content:""; position:absolute; inset:0; background: linear-gradient(90deg, rgba(46,229,157,.10), transparent 35%, transparent 65%, rgba(255,159,67,.10)); pointer-events:none; }}
.sg {{ position:relative; display:grid; grid-template-columns: 1fr auto 1fr; align-items:center; gap:10px; }}
.tm {{ display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center; }}
.tm .nm {{ font-size:1.15rem; font-weight:700; }}
.tag {{ font-size:.66rem; font-weight:700; letter-spacing:.12em; padding:3px 10px; border-radius:999px; }}
.score {{ font-size:3.4rem; font-weight:800; letter-spacing:.05em; animation: pop .7s cubic-bezier(.2,.9,.3,1.3) both; }}
.score small {{ display:block; text-align:center; font-size:.7rem; color:{MUTED}; font-weight:500; letter-spacing:.15em; }}
.meta {{ position:relative; text-align:center; color:{MUTED}; font-size:.8rem; margin-top:12px; }}
.crest {{ filter: drop-shadow(0 6px 14px rgba(0,0,0,.45)); animation: pop .6s ease both; }}
.verdict {{ background: linear-gradient(135deg, rgba(46,229,157,.12), rgba(255,159,67,.10)); border:1px solid {BORDER};
  border-radius:20px; padding:20px 22px; margin: 18px 0 10px; }}
.verdict .lbl {{ color:{MUTED}; font-size:.72rem; letter-spacing:.18em; font-weight:600; text-transform:uppercase; }}
.verdict .hl {{ font-size:1.35rem; font-weight:700; line-height:1.4; margin-top:6px; }}
.verdict .ex {{ color:#C9D5E4; font-size:.93rem; font-weight:300; margin-top:8px; line-height:1.6; }}
.grid3 {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap:14px; margin-top:6px; }}
.sc {{ background:{CARD}; border:1px solid {BORDER}; border-radius:18px; padding:18px; transition: transform .2s, border-color .2s; }}
.sc:hover {{ transform: translateY(-3px); border-color:#2C4466; }}
.sc .ic {{ font-size:1.5rem; }}
.sc .q {{ color:{MUTED}; font-size:.75rem; letter-spacing:.08em; text-transform:uppercase; font-weight:600; margin-top:4px; }}
.sc .a {{ font-size:1.02rem; font-weight:600; margin:6px 0 10px; line-height:1.45; }}
.sc .d {{ color:#B8C6D8; font-size:.84rem; font-weight:300; line-height:1.55; }}
.duel {{ display:flex; height:10px; border-radius:999px; overflow:hidden; background:{BORDER}; margin:8px 0 4px; }}
.duel span {{ display:block; height:100%; animation: grow 1.1s ease both; }}
.duel-l {{ display:flex; justify-content:space-between; font-size:.8rem; font-weight:600; }}
.kgrid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(200px,1fr)); gap:12px; margin-top:14px; }}
.kpi {{ background:{CARD}; border:1px solid {BORDER}; border-radius:16px; padding:14px 16px; }}
.kpi .l {{ color:{MUTED}; font-size:.72rem; letter-spacing:.1em; text-transform:uppercase; font-weight:600; }}
.kpi .h {{ color:{MUTED}; font-size:.72rem; font-weight:300; margin-top:4px; }}
.tl {{ position:relative; margin:6px 0 0 6px; padding-left:22px; border-left:2px dashed {BORDER}; }}
.tl .it {{ position:relative; margin-bottom:12px; font-size:.9rem; }}
.tl .it:before {{ content:"⚽"; position:absolute; left:-33px; top:-1px; background:{BG}; font-size:.95rem; }}
.tl .min {{ font-weight:700; margin-right:8px; }}
.sec {{ font-size:1.12rem; font-weight:700; margin: 1.8rem 0 .2rem; }}
.cap {{ color:{MUTED}; font-size:.8rem; font-weight:300; margin-bottom:.5rem; }}
div[data-baseweb="select"] > div {{ background:{CARD}; border-color:{BORDER}; border-radius:12px; }}
.stTabs [data-baseweb="tab-list"] {{ gap:8px; border-bottom:1px solid {BORDER}; }}
.stTabs [data-baseweb="tab"] {{ background:transparent; border-radius:10px 10px 0 0; padding:10px 16px; font-weight:500; }}
.stTabs [aria-selected="true"] {{ background:{CARD}; }}
[data-testid="stExpander"] {{ background:{CARD}; border:1px solid {BORDER}; border-radius:14px; }}
</style>""", unsafe_allow_html=True)


# ---------- Data ----------
@st.cache_data(ttl=86400, show_spinner=False)
def load_competitions():
    return sb.competitions()

@st.cache_data(ttl=86400, show_spinner=False)
def load_matches(cid, sid):
    return sb.matches(competition_id=int(cid), season_id=int(sid))

@st.cache_data(ttl=86400, show_spinner="⚽ Memuat event pertandingan…")
def load_events(mid):
    return sb.events(match_id=int(mid))


def col(df, name, default=np.nan):
    return df[name] if name in df.columns else pd.Series(default, index=df.index)


def prepare_shots(ev):
    """Shots in regular + extra time (penalty shoot-out, period 5, excluded)."""
    s = ev[(ev["type"] == "Shot") & (col(ev, "period", 1) < 5)].copy()
    s["xg"] = pd.to_numeric(col(s, "shot_statsbomb_xg", 0), errors="coerce").fillna(0)
    s["outcome"] = col(s, "shot_outcome", "Unknown").fillna("Unknown")
    s["is_goal"] = s["outcome"].eq("Goal")
    s["on_target"] = s["outcome"].isin(ON_TARGET)
    loc = col(s, "location")
    s["x"] = loc.apply(lambda v: v[0] if isinstance(v, (list, tuple)) and len(v) >= 2 else np.nan)
    s["y"] = loc.apply(lambda v: v[1] if isinstance(v, (list, tuple)) and len(v) >= 2 else np.nan)
    s["t"] = col(s, "minute", 0).fillna(0) + col(s, "second", 0).fillna(0) / 60
    s["player"] = col(s, "player", "—").fillna("—")
    return s


def team_metrics(ev, shots, team):
    sh = shots[shots["team"] == team]
    passes = ev[(ev["type"] == "Pass") & (ev["team"] == team)]
    n = len(sh)
    return {"shots": n, "on_target": int(sh["on_target"].sum()), "xg": float(sh["xg"].sum()),
            "goals": int(sh["is_goal"].sum()), "xg_per_shot": float(sh["xg"].sum() / n) if n else 0.0,
            "big": int((sh["xg"] >= 0.3).sum()), "passes": len(passes),
            "pass_acc": float(100 * col(passes, "pass_outcome").isna().sum() / len(passes)) if len(passes) else 0.0}


def goal_list(ev, shots):
    g = shots[shots["is_goal"]][["team", "player", "minute", "t"]].assign(kind="")
    og = ev[ev["type"] == "Own Goal For"] if "type" in ev.columns else ev.iloc[0:0]
    og = og[col(og, "period", 1) < 5]
    if len(og):
        og = pd.DataFrame({"team": og["team"], "player": "Gol bunuh diri lawan", "minute": col(og, "minute", 0),
                           "t": col(og, "minute", 0) + col(og, "second", 0).fillna(0) / 60, "kind": "og"})
        g = pd.concat([g, og], ignore_index=True)
    return g.sort_values("t")


# ---------- Visual helpers ----------
def initials(name):
    stop = {"FC", "AFC", "CF", "SC", "AC", "CD", "UD", "SD", "RC", "FK", "de", "del", "la", "Club"}
    words = [w for w in str(name).replace("-", " ").split() if w not in stop] or [str(name)]
    return (words[0][0] + words[1][0] if len(words) > 1 else words[0][:3]).upper()


def crest(name, color, size=76):
    """Generic shield badge with team initials (official club crests are trademarks; not used)."""
    ini = html.escape(initials(name))
    gid = "g" + str(abs(hash(name)) % 10**6)
    return (f'<svg class="crest" width="{size}" height="{int(size*1.15)}" viewBox="0 0 100 115" xmlns="http://<scrubbed-url-domain>/2000/svg">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{color}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity=".55"/></linearGradient></defs>'
            f'<path d="M50 3 L94 18 V55 C94 84 74 102 50 112 C26 102 6 84 6 55 V18 Z" fill="url(#{gid})" stroke="rgba(255,255,255,.65)" stroke-width="3"/>'
            f'<path d="M50 14 L84 25 V55 C84 78 69 93 50 101 C31 93 16 78 16 55 V25 Z" fill="rgba(7,15,28,.35)"/>'
            f'<text x="50" y="66" text-anchor="middle" font-family="Poppins, sans-serif" font-size="{28 if len(ini) < 3 else 24}" font-weight="800" fill="#fff">{ini}</text></svg>')


def duel(va, vb, fmt="{:.0f}"):
    tot = va + vb
    pa = 50 if tot == 0 else 100 * va / tot
    return (f'<div class="duel"><span style="width:{pa:.1f}%;background:{HOME}"></span>'
            f'<span style="width:{100-pa:.1f}%;background:{AWAY}"></span></div>'
            f'<div class="duel-l"><span style="color:{HOME}">{fmt.format(va)}</span><span style="color:{AWAY}">{fmt.format(vb)}</span></div>')


def short(name):
    return str(name).split(" ")[-1] if name and name != "—" else "—"


# ---------- Plain-language story ----------
def match_story(a, b, home, away, hs, as_, shots, goals):
    H, A = f'<span style="color:{HOME}">{html.escape(home)}</span>', f'<span style="color:{AWAY}">{html.escape(away)}</span>'
    name = {home: H, away: A}
    d = a["xg"] - b["xg"]
    better = home if d > 0 else away
    winner = None if hs is None or as_ is None or hs == as_ else (home if hs > as_ else away)
    loser = None if winner is None else (away if winner == home else home)
    clear = abs(d) >= 0.5

    if winner and clear and winner == better:
        hl = f"{name[winner]} menang layak — peluang mereka jelas lebih berbahaya."
    elif winner and clear:
        hl = f"{name[winner]} menang efisien, padahal {name[loser]} punya peluang yang lebih bagus."
    elif winner:
        hl = f"{name[winner]} menang tipis di laga yang peluangnya seimbang — penyelesaian akhir jadi pembeda."
    elif clear:
        hl = f"Imbang, tapi dari kualitas peluang {name[better]} sebenarnya lebih pantas menang."
    else:
        hl = "Imbang yang adil — kedua tim menciptakan peluang dengan kualitas mirip."

    ex = (f"Kalau semua peluang dikonversi sesuai rata-rata pemain profesional, skornya kira-kira "
          f"<b>{a['xg']:.1f} – {b['xg']:.1f}</b>. Skor sebenarnya <b>{hs if hs is not None else '–'} – {as_ if as_ is not None else '–'}</b>.")

    cards = []
    # 1. Who was more dangerous
    q1 = (f"{name[better]} lebih berbahaya" if clear else "Sama-sama berbahaya")
    cards.append(("🎯", "Siapa lebih mengancam?", q1,
                  "xG (expected goals) mengukur kualitas peluang: 0.1 = peluang sulit, 0.5+ = peluang emas.", duel(a["xg"], b["xg"], "{:.2f}")))
    # 2. Clinical or wasteful
    lines = []
    for t, m in [(home, a), (away, b)]:
        diff = m["goals"] - m["xg"]
        tag = "lebih tajam dari ekspektasi" if diff >= 0.5 else "kurang tajam" if diff <= -0.5 else "sesuai ekspektasi"
        lines.append(f"{name[t]}: {m['goals']} gol dari peluang senilai {m['xg']:.1f} → <b>{tag}</b>")
    ra, rb = a["goals"] - a["xg"], b["goals"] - b["xg"]
    if abs(ra - rb) < 0.5:
        ans2 = "Efektivitas kedua tim mirip"
    else:
        sharp = home if ra > rb else away
        ans2 = f"{name[sharp]} lebih efisien di depan gawang"
    cards.append(("🔥", "Tajam atau boros?", ans2, "<br>".join(lines), ""))
    # 3. Style
    poss = home if a["passes"] >= b["passes"] else away
    other = away if poss == home else home
    mp, mo = (a, b) if poss == home else (b, a)
    if abs(mp["passes"] - mo["passes"]) / max(mp["passes"], 1) < 0.08:
        st_ans = "Penguasaan bola relatif seimbang"
        st_d = f"Jumlah passing hampir sama ({a['passes']} vs {b['passes']}); akurasi {a['pass_acc']:.0f}% vs {b['pass_acc']:.0f}%."
    elif mo["xg_per_shot"] > mp["xg_per_shot"] and mo["shots"]:
        st_ans = f"{name[poss]} pegang bola, {name[other]} lebih direct"
        st_d = (f"{name[poss]} melepas {mp['passes']} passing vs {mo['passes']}, tapi tembakan {name[other]} rata-rata "
                f"lebih berbahaya ({mo['xg_per_shot']:.2f} vs {mp['xg_per_shot']:.2f} xG per tembakan).")
    else:
        st_ans = f"{name[poss]} mengontrol permainan"
        st_d = f"{name[poss]} unggul jumlah passing ({mp['passes']} vs {mo['passes']}) dan akurasi {mp['pass_acc']:.0f}% vs {mo['pass_acc']:.0f}%."
    cards.append(("🧭", "Gaya bermain", st_ans, st_d, duel(a["passes"], b["passes"])))

    # best chance per team
    best = []
    for t in (home, away):
        s = shots[shots["team"] == t]
        if len(s):
            r = s.loc[s["xg"].idxmax()]
            best.append(f"{name[t]}: <b>{html.escape(short(r['player']))}</b> menit {int(r['minute'])}' "
                        f"(xG {r['xg']:.2f}) → {OUTCOME_ID.get(r['outcome'], r['outcome'])}")
    cards.append(("⭐", "Peluang terbaik", "Momen paling menentukan tiap tim", "<br>".join(best) or "Tidak ada tembakan.", ""))

    # timeline
    tl, sh_, sa_ = [], 0, 0
    for _, r in goals.iterrows():
        if r["team"] == home: sh_ += 1
        else: sa_ += 1
        who = "Gol bunuh diri lawan" if r["kind"] == "og" else html.escape(str(r["player"]))
        tl.append(f'<div class="it"><span class="min" style="color:{HOME if r["team"]==home else AWAY}">{int(r["minute"])}\'</span>'
                  f'{who} <span style="color:{MUTED}">· {sh_}–{sa_}</span></div>')
    return hl, ex, cards, "".join(tl)


# ---------- Charts ----------
def rgba(hex_, a):
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


def base(fig, h):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT, family=FONT),
                      height=h, margin=dict(l=10, r=10, t=30, b=10),
                      hoverlabel=dict(bgcolor=CARD2, bordercolor=BORDER, font=dict(color=TEXT, family=FONT)))
    return fig


def comparison_bars(a, b, home, away):
    rows = [("Tembakan", "shots", "{:.0f}"), ("Tepat sasaran", "on_target", "{:.0f}"), ("Expected goals (xG)", "xg", "{:.2f}"),
            ("xG per tembakan", "xg_per_shot", "{:.2f}"), ("Peluang emas (xG ≥ 0.3)", "big", "{:.0f}"),
            ("Jumlah passing", "passes", "{:.0f}"), ("Akurasi passing (%)", "pass_acc", "{:.1f}")][::-1]
    labels = [r[0] for r in rows]
    ha, aw, ht, at = [], [], [], []
    for _, k, f in rows:
        tot = a[k] + b[k]; sa = 50.0 if tot == 0 else 100 * a[k] / tot
        ha.append(-sa); aw.append(100 - sa); ht.append(f.format(a[k])); at.append(f.format(b[k]))
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=ha, orientation="h", marker=dict(color=HOME, cornerradius=8), text=ht, textposition="inside",
                         insidetextanchor="start", textfont=dict(color="#04150D", size=13, family=FONT), customdata=ht,
                         hovertemplate=f"<b>{home}</b> · %{{y}}: %{{customdata}}<extra></extra>"))
    fig.add_trace(go.Bar(y=labels, x=aw, orientation="h", marker=dict(color=AWAY, cornerradius=8), text=at, textposition="inside",
                         insidetextanchor="end", textfont=dict(color="#231200", size=13, family=FONT), customdata=at,
                         hovertemplate=f"<b>{away}</b> · %{{y}}: %{{customdata}}<extra></extra>"))
    fig.update_layout(barmode="relative", bargap=0.38, showlegend=False, xaxis=dict(range=[-100, 100], visible=False),
                      yaxis=dict(tickfont=dict(size=13), automargin=True), transition=dict(duration=600, easing="cubic-in-out"))
    fig.add_vline(x=0, line_color=BORDER, line_width=2)
    return base(fig, 400)


def draw_pitch(fig):
    L = dict(color=LINE, width=1.6)
    shapes = [dict(type="rect", x0=0, y0=0, x1=120, y1=80, line=L, fillcolor=PITCH, layer="below")]
    shapes += [dict(type="rect", x0=i, y0=0, x1=i + 12, y1=80, line=dict(width=0), fillcolor="rgba(255,255,255,0.03)", layer="below")
               for i in range(0, 120, 24)]
    shapes += [dict(type="line", x0=60, y0=0, x1=60, y1=80, line=L), dict(type="circle", x0=50, y0=30, x1=70, y1=50, line=L),
               dict(type="rect", x0=0, y0=18, x1=18, y1=62, line=L), dict(type="rect", x0=102, y0=18, x1=120, y1=62, line=L),
               dict(type="rect", x0=0, y0=30, x1=6, y1=50, line=L), dict(type="rect", x0=114, y0=30, x1=120, y1=50, line=L),
               dict(type="rect", x0=-2, y0=36, x1=0, y1=44, line=L), dict(type="rect", x0=120, y0=36, x1=122, y1=44, line=L)]
    fig.update_layout(shapes=shapes, xaxis=dict(range=[-4, 124], visible=False, fixedrange=True),
                      yaxis=dict(range=[82, -3], visible=False, scaleanchor="x", fixedrange=True))
    return fig


def shot_map(shots, home, away):
    fig = draw_pitch(go.Figure())
    for team, color, mirror in [(home, HOME, False), (away, AWAY, True)]:
        s = shots[(shots["team"] == team) & shots["x"].notna()].copy()
        if mirror:
            s["x"], s["y"] = 120 - s["x"], 80 - s["y"]
        for is_goal in (False, True):
            d = s[s["is_goal"] == is_goal]
            if d.empty:
                continue
            fig.add_trace(go.Scatter(
                x=d["x"], y=d["y"], mode="markers", name=f"{team} · {'Gol' if is_goal else 'Tembakan'}",
                marker=dict(size=9 + 42 * np.sqrt(d["xg"]), color=color if is_goal else rgba(color, .18),
                            symbol="star" if is_goal else "circle", line=dict(color=color if not is_goal else "#fff", width=2 if not is_goal else 1.2)),
                customdata=np.stack([d["player"], d["minute"], d["xg"], d["outcome"].map(lambda o: OUTCOME_ID.get(o, o))], axis=-1),
                hovertemplate="<b>%{customdata[0]}</b><br>Menit %{customdata[1]}'<br>xG %{customdata[2]:.2f}<br>%{customdata[3]}<extra></extra>"))
    fig.add_annotation(x=30, y=-1.6, text=f"◀  {away} menyerang", showarrow=False, font=dict(color=AWAY, size=12))
    fig.add_annotation(x=90, y=-1.6, text=f"{home} menyerang  ▶", showarrow=False, font=dict(color=HOME, size=12))
    fig.update_layout(legend=dict(orientation="h", y=-0.03, x=0.5, xanchor="center", font=dict(size=11)))
    return base(fig, 560)


def momentum(shots, home, away):
    end = int(max(90, shots["t"].max() if len(shots) else 90))
    bins = list(range(0, end + 5, 5))
    fig = go.Figure()
    for team, color, sign in [(home, HOME, 1), (away, AWAY, -1)]:
        s = shots[shots["team"] == team]
        v = s.groupby(pd.cut(s["t"], bins, right=False), observed=False)["xg"].sum().values
        fig.add_trace(go.Bar(x=[b + 2.5 for b in bins[:-1]], y=sign * v, marker=dict(color=color, cornerradius=4), name=team,
                             customdata=v, hovertemplate=f"<b>{team}</b><br>Menit %{{x:.0f}}±2<br>xG %{{customdata:.2f}}<extra></extra>"))
    for m in (45, 90):
        fig.add_vline(x=m, line_dash="dot", line_color=MUTED, opacity=.5)
    fig.update_layout(barmode="relative", bargap=.15, legend=dict(orientation="h", y=1.15, x=0),
                      xaxis=dict(title="Menit", gridcolor=BORDER, range=[0, end + 1]),
                      yaxis=dict(title="← tamu   xG per 5 menit   tuan rumah →", gridcolor=BORDER, zeroline=True, zerolinecolor=MUTED, automargin=True))
    return base(fig, 360)


def xg_timeline(shots, home, away):
    fig = go.Figure()
    end = max(90, float(shots["t"].max()) if len(shots) else 90)
    for team, color in [(home, HOME), (away, AWAY)]:
        s = shots[shots["team"] == team].sort_values("t")
        cum = s["xg"].cumsum()
        x = [0] + s["t"].tolist() + [end]
        y = [0] + cum.tolist(); y = y + [y[-1]]
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=color, width=3, shape="hv"), name=team,
                                 hovertemplate=f"<b>{team}</b><br>Menit %{{x:.0f}}'<br>xG kumulatif %{{y:.2f}}<extra></extra>"))
        gm = s["is_goal"]
        if gm.any():
            fig.add_trace(go.Scatter(x=s.loc[gm, "t"], y=cum[gm], mode="markers+text", showlegend=False,
                                     marker=dict(symbol="star", size=17, color=color, line=dict(color="#fff", width=1)),
                                     text=["⚽ " + short(p) for p in s.loc[gm, "player"]], textposition="top center",
                                     textfont=dict(size=11), hovertemplate=f"<b>GOL {team}</b> · menit %{{x:.0f}}'<extra></extra>"))
    for m in (45, 90):
        fig.add_vline(x=m, line_dash="dot", line_color=MUTED, opacity=.5)
    fig.update_layout(xaxis=dict(title="Menit", gridcolor=BORDER, range=[0, end + 1]),
                      yaxis=dict(title="xG kumulatif", gridcolor=BORDER, automargin=True), legend=dict(orientation="h", y=1.15, x=0))
    return base(fig, 400)


# ---------- UI ----------
st.markdown('<div class="hero fu"><span class="ball">⚽</span><div><div class="kicker">Football Intelligence Lab · v1.2</div>'
            '<div class="title">Match Intelligence Dashboard</div>'
            '<div class="sub">Cerita pertandingan dalam 30 detik — siapa lebih berbahaya, siapa lebih tajam, dan kapan momentum berubah.</div></div></div>',
            unsafe_allow_html=True)

try:
    comps = load_competitions().copy()
except Exception as e:
    st.error("Gagal memuat daftar kompetisi dari StatsBomb Open Data. Coba refresh beberapa saat lagi.")
    with st.expander("Detail teknis"):
        st.code(str(e))
    st.stop()

comps["label"] = comps["competition_name"].astype(str) + " · " + comps["season_name"].astype(str)
comps = comps.sort_values(["competition_name", "season_name"], ascending=[True, False]).reset_index(drop=True)
target = comps["label"].eq("Champions League · 2018/2019")
default_idx = int(comps.index[target][0]) if target.any() else 0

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
goals = goal_list(ev, shots)
meta = " · ".join(x for x in [str(g["match_date"]), comp["label"],
                              g.get("competition_stage") if isinstance(g.get("competition_stage"), str) else "",
                              g.get("stadium") if isinstance(g.get("stadium"), str) else ""] if x)

def result_tag(me, opp):
    if me is None or opp is None:
        return ""
    t, c = ("MENANG", HOME) if me > opp else ("KALAH", "#FF6B6B") if me < opp else ("IMBANG", MUTED)
    return f'<span class="tag" style="background:{c}22;color:{c};border:1px solid {c}55">{t}</span>'

st.markdown(
    f'<div class="score-card fu d1"><div class="sg">'
    f'<div class="tm">{crest(home, HOME)}<div class="nm">{html.escape(home)}</div>{result_tag(hs, as_)}</div>'
    f'<div class="score">{hs if hs is not None else "–"} : {as_ if as_ is not None else "–"}<small>FULL TIME</small></div>'
    f'<div class="tm">{crest(away, AWAY)}<div class="nm">{html.escape(away)}</div>{result_tag(as_, hs)}</div>'
    f'</div><div class="meta">{html.escape(meta)}</div></div>', unsafe_allow_html=True)

hl, ex, cards, tl = match_story(a, b, home, away, hs, as_, shots, goals)
st.markdown(f'<div class="verdict fu d2"><div class="lbl">🧠 Ringkasan 30 detik</div><div class="hl">{hl}</div><div class="ex">{ex}</div></div>',
            unsafe_allow_html=True)

card_html = "".join(f'<div class="sc fu d{min(i+2,5)}"><div class="ic">{ic}</div><div class="q">{q}</div><div class="a">{ans}</div>'
                    f'{bar}<div class="d">{dsc}</div></div>' for i, (ic, q, ans, dsc, bar) in enumerate(cards))
st.markdown(f'<div class="grid3">{card_html}</div>', unsafe_allow_html=True)

def kpi(label, va, vb, fmt, help_):
    return f'<div class="kpi fu d3"><div class="l">{label}</div>{duel(va, vb, fmt)}<div class="h">{help_}</div></div>'

st.markdown('<div class="kgrid">' + kpi("Tembakan", a["shots"], b["shots"], "{:.0f}", "Tanpa adu penalti")
            + kpi("Tepat sasaran", a["on_target"], b["on_target"], "{:.0f}", "Gol + diselamatkan kiper")
            + kpi("Peluang emas", a["big"], b["big"], "{:.0f}", "Tembakan dengan xG ≥ 0.3")
            + kpi("Akurasi passing", a["pass_acc"], b["pass_acc"], "{:.0f}%", "Passing tanpa outcome gagal") + '</div>',
            unsafe_allow_html=True)

with st.expander("❓ Apa itu xG? (penjelasan 20 detik)"):
    st.markdown("**xG (expected goals)** adalah peluang sebuah tembakan menjadi gol, berdasarkan ribuan tembakan serupa. "
                "Tembakan dengan xG **0.30** artinya kira-kira **3 dari 10** tembakan seperti itu berbuah gol. "
                "Jumlahkan semua xG satu tim → gambaran berapa gol yang *pantas* mereka cetak.")

st.markdown('<div class="sec">📊 Analisis visual</div>', unsafe_allow_html=True)
cfg = {"displayModeBar": False}
t1, t2, t3, t4, t5 = st.tabs(["🎯 Shot map", "⚡ Momentum", "📈 Alur xG", "📊 Head-to-head", "👤 Pemain & gol"])
with t1:
    st.markdown('<div class="cap">Lingkaran = tembakan (makin besar = makin berbahaya). ★ = gol. Arahkan kursor untuk detail.</div>', unsafe_allow_html=True)
    st.plotly_chart(shot_map(shots, home, away), width="stretch", config=cfg)
with t2:
    st.markdown('<div class="cap">Bar ke atas = tuan rumah menekan, bar ke bawah = tamu menekan. Tinggi bar = total xG dalam 5 menit.</div>', unsafe_allow_html=True)
    st.plotly_chart(momentum(shots, home, away), width="stretch", config=cfg)
with t3:
    st.markdown('<div class="cap">Garis naik setiap ada tembakan, sebesar nilai xG-nya. ★ = gol.</div>', unsafe_allow_html=True)
    st.plotly_chart(xg_timeline(shots, home, away), width="stretch", config=cfg)
with t4:
    st.markdown(f'<div class="cap">Panjang bar = porsi tiap tim dari total. <span style="color:{HOME}">■ {html.escape(home)}</span> &nbsp; '
                f'<span style="color:{AWAY}">■ {html.escape(away)}</span></div>', unsafe_allow_html=True)
    st.plotly_chart(comparison_bars(a, b, home, away), width="stretch", config=cfg)
with t5:
    l, r = st.columns([1, 1.6])
    with l:
        st.markdown('<div class="cap">Urutan gol</div>' + (f'<div class="tl">{tl}</div>' if tl else '<div class="cap">Tidak ada gol.</div>'),
                    unsafe_allow_html=True)
    with r:
        if shots.empty:
            st.info("Tidak ada data tembakan.")
        else:
            p = (shots.groupby(["team", "player"], as_index=False)
                 .agg(Tembakan=("xg", "size"), Gol=("is_goal", "sum"), xG=("xg", "sum"))
                 .sort_values("xG", ascending=False).rename(columns={"team": "Tim", "player": "Pemain"}))
            st.dataframe(p, hide_index=True, width="stretch", height=320,
                         column_config={"xG": st.column_config.ProgressColumn("xG", format="%.2f", min_value=0, max_value=float(max(p["xG"].max(), .01)))})

st.markdown('<div class="cap" style="margin-top:2.2rem;text-align:center">Data: StatsBomb Open Data (event data, bukan tracking per frame) · '
            'xG model StatsBomb · Adu penalti tidak dihitung · Lambang tim adalah badge generik berbasis inisial, bukan logo resmi klub · '
            'Proyek portfolio non-komersial</div>', unsafe_allow_html=True)
