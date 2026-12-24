import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from statsbombpy import sb

st.set_page_config(page_title='Football Intelligence Lab', page_icon='⚽', layout='wide')
st.markdown('''<style>.stApp{background:#0b1728;color:#e8f3f2}[data-testid="stMetric"]{background:#142b3e;padding:16px;border-radius:12px;border:1px solid #22536a}h1,h2,h3{color:#e9fff8!important}</style>''', unsafe_allow_html=True)
st.title('⚽ Football Intelligence Lab')
st.caption('Multi-Team Match Comparison | Dark Professional')
st.info('Analisis event StatsBomb, bukan tracking bola per frame.')

@st.cache_data(ttl=3600)
def competitions(): return sb.competitions()
@st.cache_data(ttl=3600)
def matches(cid,sid): return sb.matches(competition_id=int(cid),season_id=int(sid))
@st.cache_data(ttl=3600)
def events(mid): return sb.events(match_id=int(mid))

def stats(df,team):
    d=df[df.team.eq(team)]
    shots=d[d.type.eq('Shot')]
    passes=d[d.type.eq('Pass')]
    xg=pd.to_numeric(shots['shot_statsbomb_xg'],errors='coerce').sum() if 'shot_statsbomb_xg' in shots else 0
    complete=passes['pass_outcome'].isna().sum() if 'pass_outcome' in passes else 0
    return {'Gol':int(shots['shot_outcome'].eq('Goal').sum()) if 'shot_outcome' in shots else 0,'Tembakan':len(shots),'xG':round(float(xg),2),'Passing':len(passes),'Akurasi passing (%)':round(100*complete/max(len(passes),1),1)}

try:
    comps=competitions()
    comps['label']=comps.competition_name.astype(str)+' | '+comps.season_name.astype(str)
    ci=st.selectbox('Kompetisi dan musim',range(len(comps)),format_func=lambda i:comps.iloc[i]['label'])
    c=comps.iloc[ci]
    games=matches(c.competition_id,c.season_id)
    games['label']=games.home_team.astype(str)+' vs '+games.away_team.astype(str)+' | '+games.match_date.astype(str)
    mi=st.selectbox('Pertandingan',range(len(games)),format_func=lambda i:games.iloc[i]['label'])
    match=games.iloc[mi]
    df=events(match.match_id)
    home,away=match.home_team,match.away_team
    a,b=stats(df,home),stats(df,away)
    st.subheader(f'{home} vs {away}')
    left,right=st.columns(2)
    for col,name,s in [(left,home,a),(right,away,b)]:
        with col:
            st.markdown('### '+name)
            x,y,z=st.columns(3)
            x.metric('Gol',s['Gol']);y.metric('Tembakan',s['Tembakan']);z.metric('xG',s['xG'])
            st.metric('Akurasi passing',str(s['Akurasi passing (%)'])+'%')
    st.subheader('Perbandingan statistik')
    st.dataframe(pd.DataFrame({home:a,away:b}).T,use_container_width=True)
    st.subheader('Shot map')
    fig,ax=plt.subplots(figsize=(10,5),facecolor='#142b3e')
    ax.set_facecolor('#142b3e')
    ax.plot([0,120,120,0,0],[0,0,80,80,0],color='#83afb1')
    ax.axvline(60,color='#83afb1')
    ax.add_patch(plt.Circle((60,40),10,fill=False,color='#83afb1'))
    for team,color in [(home,'#19c89b'),(away,'#ffb45c')]:
        shots=df[(df.team.eq(team)) & (df.type.eq('Shot'))]
        coords=[v for v in shots.location.dropna() if isinstance(v,(list,tuple)) and len(v)>=2]
        if coords: ax.scatter([v[0] for v in coords],[v[1] for v in coords],label=team,color=color,s=50,alpha=.8)
    ax.set_xlim(0,120);ax.set_ylim(0,80);ax.set_xticks([]);ax.set_yticks([])
    ax.legend(facecolor='#142b3e',labelcolor='white')
    st.pyplot(fig)
    st.caption('Lokasi tembakan menggunakan koordinat event. Arah serangan belum dinormalisasi.')
except Exception as e:
    st.error('Data belum berhasil dimuat. Periksa koneksi dan dependensi.')
    with st.expander('Detail error'): st.code(str(e))
st.caption('Data: StatsBomb Open Data. Sertakan atribusi resmi StatsBomb saat publikasi.')
