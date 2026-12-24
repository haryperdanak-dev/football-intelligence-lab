"""Tactical Explorer and honest historical predictive baseline.

Only event locations are used for tactical maps. The prediction uses ONLY
matches dated before the selected match, never its result or event data.
"""
import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from statsbombpy import sb

st.set_page_config(page_title="Tactical & Predictive | Football Intelligence Lab", page_icon="⚽", layout="wide")
GREEN, ORANGE, BG, FG = "#2EE59D", "#FF9F43", "#070F1C", "#EEF3F9"
st.markdown("""<style>@import url('https://<scrubbed-url-domain>/css2?family=Poppins:wght@400;500;600;700&display=swap');
html,body,.stApp,[data-testid="stMarkdownContainer"] * {font-family:Poppins,sans-serif!important}
.stApp{background:#070F1C;color:#EEF3F9}.block-container{max-width:1220px;padding-top:1.7rem}
[data-testid="stMetric"]{background:#12233A;border:1px solid #29405D;border-radius:14px;padding:12px}
</style>""", unsafe_allow_html=True)
st.title("⚽ Tactical Explorer & Predictive Lab")
st.caption("V1.3 · Peta taktik dari event nyata + baseline prediksi dari pertandingan sebelumnya")
st.info("Penting: lokasi event passing bukan posisi seluruh pemain. Prediksi di sini adalah model statistik sederhana, bukan AI tracking dan belum tervalidasi sebagai alat taruhan.")

@st.cache_data(ttl=86400, show_spinner=False)
def comps(): return sb.competitions()
@st.cache_data(ttl=86400, show_spinner=False)
def games(cid,sid): return sb.matches(competition_id=int(cid),season_id=int(sid))
@st.cache_data(ttl=86400, show_spinner=False)
def events(mid): return sb.events(match_id=int(mid))

def c(df,key,default=np.nan):
    return df[key] if key in df.columns else pd.Series(default,index=df.index)

def point(v):
    return v if isinstance(v,(list,tuple)) and len(v)>=2 else [np.nan,np.nan]

def pass_data(ev,team):
    p=ev[(ev['type']=='Pass') & (ev['team']==team)].copy()
    p[['x','y']]=pd.DataFrame(c(p,'location').map(point).tolist(),index=p.index)
    p[['ex','ey']]=pd.DataFrame(c(p,'pass_end_location').map(point).tolist(),index=p.index)
    p['complete']=c(p,'pass_outcome').isna()
    p['recipient']=c(p,'pass_recipient','Unknown').fillna('Unknown')
    p['player']=c(p,'player','Unknown').fillna('Unknown')
    # StatsBomb coordinates always point towards the attacking goal at x=120.
    p['progress']=p['ex']-p['x']
    p['progressive']=p['complete'] & (p['progress']>=10) & (p['progress']>=.20*(120-p['x']))
    return p.dropna(subset=['x','y','ex','ey'])

def pitch(fig):
    shapes=[dict(type='rect',x0=0,y0=0,x1=120,y1=80,line=dict(color='#477D69',width=2),fillcolor='#103428',layer='below'),
            dict(type='line',x0=60,y0=0,x1=60,y1=80,line=dict(color='#477D69')),
            dict(type='circle',x0=50,y0=30,x1=70,y1=50,line=dict(color='#477D69')),
            dict(type='rect',x0=102,y0=18,x1=120,y1=62,line=dict(color='#477D69')),
            dict(type='rect',x0=0,y0=18,x1=18,y1=62,line=dict(color='#477D69'))]
    fig.update_layout(shapes=shapes,paper_bgcolor=BG,plot_bgcolor=BG,font=dict(color=FG,family='Poppins'),
        height=480,margin=dict(l=5,r=5,t=28,b=8),xaxis=dict(range=[-3,123],visible=False),
        yaxis=dict(range=[82,-2],visible=False,scaleanchor='x'),showlegend=False)
    return fig

def passes_plot(p,progressive_only):
    p=p[p['progressive']] if progressive_only else p[p['complete']]
    fig=go.Figure()
    if len(p)>700: p=p.iloc[::math.ceil(len(p)/700)]
    for _,r in p.iterrows():
        fig.add_trace(go.Scatter(x=[r['x'],r['ex']],y=[r['y'],r['ey']],mode='lines',
          line=dict(color=GREEN if r['progressive'] else '#7896AB',width=2 if r['progressive'] else 1),
          opacity=.65,hovertemplate=f"{r['player']} → {r['recipient']}<br>Progresi: {r['progress']:.1f} unit<extra></extra>"))
    return pitch(fig)

def zones(p):
    p=p[p['complete']].copy()
    if p.empty: return pd.DataFrame(columns=['Zona','Passing selesai','Persentase'])
    p['Zona']=pd.cut(p['ex'],[0,40,80,120],labels=['Sepertiga bertahan','Sepertiga tengah','Sepertiga menyerang'],include_lowest=True)
    d=p.groupby('Zona',observed=False).size().reset_index(name='Passing selesai')
    d['Persentase']=(100*d['Passing selesai']/max(1,len(p))).round(1)
    return d

def poisson_probs(lh,la,max_goals=12):
    ph=np.array([math.exp(-lh)*lh**i/math.factorial(i) for i in range(max_goals+1)])
    pa=np.array([math.exp(-la)*la**i/math.factorial(i) for i in range(max_goals+1)])
    matrix=np.outer(ph,pa);matrix/=matrix.sum()
    return float(np.tril(matrix,-1).sum()),float(np.trace(matrix)),float(np.triu(matrix,1).sum()),matrix

def historic_prediction(matches,selected):
    """Simple shrinkage baseline, strictly chronological, no selected-match leakage."""
    earlier=matches[pd.to_datetime(matches['match_date'])<pd.to_datetime(selected['match_date'])].copy()
    earlier=earlier.dropna(subset=['home_score','away_score'])
    h,a=selected['home_team'],selected['away_team']
    hgames=earlier[(earlier.home_team==h)|(earlier.away_team==h)].tail(8)
    agames=earlier[(earlier.home_team==a)|(earlier.away_team==a)].tail(8)
    if len(hgames)<3 or len(agames)<3 or len(earlier)<6: return None,len(hgames),len(agames)
    def rates(g,t):
        gf=np.where(g.home_team==t,g.home_score,g.away_score).astype(float)
        ga=np.where(g.home_team==t,g.away_score,g.home_score).astype(float)
        return gf.mean(),ga.mean()
    hg,hc=rates(hgames,h);ag,ac=rates(agames,a)
    avg=max(.2,float((earlier.home_score.sum()+earlier.away_score.sum())/(2*len(earlier))))
    # 3 pseudo-matches of shrinkage toward competition average to avoid extreme small samples.
    def shrink(v,n): return (n*v+3*avg)/(n+3)
    lh=max(.15,min(5,(shrink(hg,len(hgames))+shrink(ac,len(agames)))/2))
    la=max(.15,min(5,(shrink(ag,len(agames))+shrink(hc,len(hgames)))/2))
    return (lh,la),len(hgames),len(agames)

try:
    co=comps().copy();co['label']=co.competition_name.astype(str)+' · '+co.season_name.astype(str)
    target=co['label'].eq('Champions League · 2018/2019')
    ix=int(np.flatnonzero(target)[0]) if target.any() else 0
    i=st.selectbox('Kompetisi dan musim',range(len(co)),index=ix,format_func=lambda j:co.iloc[j]['label'])
    co_row=co.iloc[i];m=games(co_row.competition_id,co_row.season_id).sort_values('match_date').reset_index(drop=True)
    j=st.selectbox('Pertandingan',range(len(m)),index=len(m)-1,format_func=lambda k:f"{m.iloc[k]['match_date']} · {m.iloc[k]['home_team']} vs {m.iloc[k]['away_team']}")
    selected=m.iloc[j]
except Exception as exc:
    st.error('Data kompetisi belum dapat dimuat.');st.code(str(exc));st.stop()

home,away=selected.home_team,selected.away_team
st.subheader(f'{home} vs {away}')
tactical,predictive=st.tabs(['🗺️ Tactical Explorer','🔮 Prediksi historis'])
with tactical:
    try: ev=events(selected.match_id)
    except Exception as exc:
        st.error('Event pertandingan belum bisa dimuat.');st.code(str(exc));st.stop()
    team=st.radio('Tim yang dianalisis',[home,away],horizontal=True)
    p=pass_data(ev,team)
    completed=p[p.complete]
    st.metric('Passing selesai',len(completed))
    st.metric('Progressive passes (definisi eksplorasi)',int(p.progressive.sum()))
    st.caption('Progressive pass di sini = passing sukses yang bergerak minimal 10 unit ke arah gawang dan mengurangi jarak horizontal ke gawang minimal 20%. Ini definisi kerja, bukan standar universal.')
    mode=st.toggle('Tampilkan hanya progressive passes',value=True)
    st.plotly_chart(passes_plot(p,mode),use_container_width=True,config={'displayModeBar':False})
    st.markdown('**Ke mana bola paling sering dikirim?**')
    z=zones(p)
    st.bar_chart(z.set_index('Zona')['Passing selesai'],color=GREEN)
    st.dataframe(z,hide_index=True,use_container_width=True)
    if len(p):
        share=100*p.progressive.sum()/len(p)
        st.info(f'{team} menyelesaikan {len(completed)} passing yang tercatat. Sekitar {share:.1f}% dari semua passing tercatat memenuhi definisi progressive pass kita. Ini menggambarkan progresi bola, bukan pergerakan tanpa bola atau formasi.')
with predictive:
    st.markdown('### Prediksi sebelum pertandingan (historical baseline)')
    st.caption('Menggunakan gol cetak dan kebobolan dari maksimal 8 pertandingan terdahulu tiap tim dalam kompetisi/musim terpilih. Tidak menggunakan hasil pertandingan yang sedang dipilih.')
    params,nh,na=historic_prediction(m,selected)
    if params is None:
        st.warning(f'Data historis belum cukup: {home} punya {nh} pertandingan sebelumnya, {away} punya {na}. Minimal 3 masing-masing dan 6 pertandingan kompetisi diperlukan. Coba pilih pertandingan lebih akhir atau kompetisi dengan lebih banyak data.')
    else:
        lh,la=params
        ph,pd_,pa,mat=poisson_probs(lh,la)
        x,y,z=st.columns(3)
        x.metric(f'{home} menang',f'{ph*100:.1f}%')
        y.metric('Imbang',f'{pd_*100:.1f}%')
        z.metric(f'{away} menang',f'{pa*100:.1f}%')
        st.caption(f'Perkiraan gol rata-rata model: {home} {lh:.2f} · {away} {la:.2f}. Sampel: {nh} dan {na} pertandingan sebelumnya.')
        fig=go.Figure(go.Heatmap(z=mat[:6,:6],x=list(range(6)),y=list(range(6)),colorscale=[[0,'#101D30'],[1,GREEN]],
             hovertemplate='Gol tuan rumah %{y} · Gol tamu %{x}<br>Peluang %{z:.1%}<extra></extra>'))
        fig.update_layout(title='Skenario skor (0–5 gol)',xaxis_title=f'Gol {away}',yaxis_title=f'Gol {home}',
                          paper_bgcolor=BG,plot_bgcolor=BG,font=dict(color=FG,family='Poppins'),height=430)
        st.plotly_chart(fig,use_container_width=True)
        st.warning('Eksperimen, bukan probabilitas yang sudah dikalibrasi. Model Poisson sederhana ini tidak memahami cedera, susunan pemain, taktik, kekuatan lawan, atau perbedaan kandang/tandang. Jangan digunakan untuk taruhan atau keputusan finansial.')
        with st.expander('Metode dan lesson learned'):
            st.markdown('**Pelajaran 1:** Tidak boleh membocorkan skor pertandingan target ke model. **Pelajaran 2:** Sampel kecil harus ditarik mendekati rata-rata kompetisi (3 pertandingan semu). **Pelajaran 3:** Prediksi harus diberi batasan dan diuji secara kronologis sebelum dipercaya. **Pelajaran 4:** xG pertandingan target hanya boleh untuk analisis sesudah pertandingan, bukan prediksi sebelum kickoff.')

st.caption('Sumber: StatsBomb Open Data. Event-based tactical analytics ≠ tracking pemain. Prediksi adalah baseline Poisson belum divalidasi, bukan machine learning terlatih.')
