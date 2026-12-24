"""Football Intelligence Lab: honest, chronological predictive model validation.

This page uses StatsBomb Open Data match results. Features are built using
strictly earlier games; train/test split is chronological. Never use the
selected game's score as a feature. Not a calibrated betting model.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="Model Validation | Football Intelligence Lab", page_icon="⚽", layout="wide")
st.markdown("""<style>@import url('https://<scrubbed-url-domain>/css2?family=Poppins:wght@400;500;600;700&display=swap');
html,body,.stApp,[data-testid="stMarkdownContainer"] *{font-family:Poppins,sans-serif!important}
.stApp{background:#070F1C;color:#EEF3F9}.block-container{max-width:1180px;padding-top:1.7rem}
[data-testid="stMetric"]{background:#13223A;border:1px solid #29405D;border-radius:14px;padding:12px}
</style>""",unsafe_allow_html=True)
st.title('⚽ Predictive Intelligence: Model Validation')
st.caption('V1.4 · Belajar dari pertandingan sebelumnya, lalu uji di pertandingan yang belum pernah dilihat model')
st.info('Ini eksperimen ML dengan evaluasi kronologis. Tidak memakai data pertandingan target saat membuat fitur. Prediksi belum layak digunakan untuk taruhan atau keputusan finansial.')

@st.cache_data(ttl=86400,show_spinner=False)
def load_competitions():
    from statsbombpy import sb
    return sb.competitions()

@st.cache_data(ttl=86400,show_spinner=False)
def load_matches(cid,sid):
    from statsbombpy import sb
    return sb.matches(competition_id=int(cid),season_id=int(sid))

LABELS=['Kandang menang','Imbang','Tandang menang']
COLORS=['#2EE59D','#A0AEC0','#FF9F43']
FEATURES=['home_goals_for','home_goals_against','away_goals_for','away_goals_against','home_form','away_form','home_games','away_games']


def historical_features(matches,lookback=5,min_games=3):
    """For each fixture, derive team form from games with strictly earlier dates.

    Same-day matches are processed in batches so their outcomes cannot leak into
    one another. Games missing results are never added to the history.
    """
    m=matches.copy()
    m['date']=pd.to_datetime(m['match_date'],errors='coerce')
    m=m.dropna(subset=['date','home_team','away_team','home_score','away_score'])
    m=m.sort_values(['date','match_id'] if 'match_id' in m else ['date'],kind='stable')
    history={}; rows=[]
    def team_features(t):
        h=history.get(t,[])[-lookback:]
        if len(h)<min_games: return None
        return [np.mean([x[0] for x in h]),np.mean([x[1] for x in h]),np.mean([x[2] for x in h]),len(h)]
    for date,day in m.groupby('date',sort=True):
        for _,r in day.iterrows():
            h=team_features(r['home_team']); a=team_features(r['away_team'])
            if h is None or a is None: continue
            outcome=0 if r.home_score>r.away_score else 1 if r.home_score==r.away_score else 2
            row={'date':date,'match':f"{r.home_team} vs {r.away_team}",'actual':outcome,
                 'home_team':r.home_team,'away_team':r.away_team}
            row.update(dict(zip(FEATURES,h+a)))
            rows.append(row)
        # Add all completed results only after all fixtures of the date are evaluated.
        for _,r in day.iterrows():
            hs,aws=float(r.home_score),float(r.away_score)
            history.setdefault(r.home_team,[]).append((hs,aws,3 if hs>aws else 1 if hs==aws else 0))
            history.setdefault(r.away_team,[]).append((aws,hs,3 if aws>hs else 1 if hs==aws else 0))
    return pd.DataFrame(rows)


def predict_and_evaluate(rows,test_fraction=.30):
    """Train on earlier dates; hold out later dates; compare to frequency prior."""
    dates=sorted(rows['date'].unique())
    cutoff_idx=max(1,min(len(dates)-1,int(len(dates)*(1-test_fraction))))
    cutoff=dates[cutoff_idx]
    train=rows[rows.date<cutoff].copy(); test=rows[rows.date>=cutoff].copy()
    if len(train)<20 or len(test)<8 or train.actual.nunique()<3:
        return None,train,test
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,C=0.5))
    model.fit(train[FEATURES].to_numpy(float),train.actual.to_numpy(int))
    raw=model.predict_proba(test[FEATURES].to_numpy(float))
    probs=np.zeros((len(test),3))
    for j,klass in enumerate(model.classes_): probs[:,int(klass)]=raw[:,j]
    counts=train.actual.value_counts().reindex(range(3),fill_value=0).to_numpy()
    prior=(counts+1)/(len(train)+3)  # Laplace smoothing
    baseline=np.tile(prior,(len(test),1))
    truth=np.eye(3)[test.actual.to_numpy(int)]
    def score(p):
        p=np.clip(p,1e-9,1)
        return {'accuracy':float(np.mean(p.argmax(axis=1)==test.actual.to_numpy(int))),
                'brier':float(np.mean(np.sum((p-truth)**2,axis=1))),
                'logloss':float(-np.mean(np.sum(truth*np.log(p),axis=1)))}
    return {'model':score(probs),'baseline':score(baseline),'probs':probs,'prior':prior,'cutoff':cutoff},train,test

try:
    comps=load_competitions().copy()
    comps['label']=comps.competition_name.astype(str)+' · '+comps.season_name.astype(str)
    # Open-data competitions can have only a handful of matches: let user choose.
    selected=st.selectbox('Kompetisi dan musim',range(len(comps)),format_func=lambda i:comps.iloc[i]['label'])
    c=comps.iloc[selected]
    matches=load_matches(c.competition_id,c.season_id)
except Exception as e:
    st.error('Belum bisa memuat data pertandingan.');st.code(str(e));st.stop()

lookback=st.slider('Jumlah pertandingan sebelumnya untuk menghitung performa tim',3,10,5)
rows=historical_features(matches,lookback=lookback,min_games=3)
st.caption(f"Pertandingan di dataset: {len(matches)} · Baris dengan riwayat minimal 3 pertandingan per tim: {len(rows)}")
if rows.empty or len(rows)<30:
    st.warning('Belum cukup pertandingan dengan riwayat lengkap untuk melatih dan menguji model. Pilih kompetisi/musim yang memiliki lebih banyak pertandingan. Data yang tidak cukup tidak akan diganti dengan angka buatan.')
    st.stop()

result,train,test=predict_and_evaluate(rows)
if result is None:
    st.warning(f'Data validasi belum memadai: {len(train)} pertandingan pelatihan dan {len(test)} pertandingan pengujian. Butuh minimal 20 train, 8 test, dan semua tiga hasil pertandingan ada di train.')
    st.stop()

st.subheader('Hasil backtest kronologis')
st.caption(f"Latih pada {len(train)} pertandingan sebelum {pd.Timestamp(result['cutoff']).date()}; uji pada {len(test)} pertandingan setelahnya. Semua fitur dihitung hanya dari pertandingan yang lebih awal.")
left,right=st.columns(2)
with left:
    st.markdown('**Logistic Regression (ML)**')
    st.metric('Akurasi',f"{result['model']['accuracy']*100:.1f}%")
    st.metric('Brier score (lebih kecil lebih baik)',f"{result['model']['brier']:.3f}")
    st.metric('Log loss (lebih kecil lebih baik)',f"{result['model']['logloss']:.3f}")
with right:
    st.markdown('**Baseline: frekuensi hasil sebelumnya**')
    st.metric('Akurasi',f"{result['baseline']['accuracy']*100:.1f}%")
    st.metric('Brier score',f"{result['baseline']['brier']:.3f}")
    st.metric('Log loss',f"{result['baseline']['logloss']:.3f}")

if result['model']['brier']<result['baseline']['brier']:
    st.success('Dalam sampel pengujian ini, ML mengungguli baseline menurut Brier score. Ini belum membuktikan model akan unggul pada kompetisi lain.')
else:
    st.warning('Dalam sampel pengujian ini, ML belum mengungguli baseline menurut Brier score. Jangan menganggap model kompleks otomatis lebih baik.')

fig=go.Figure()
for i,name in enumerate(LABELS):
    fig.add_trace(go.Bar(name=name,x=list(range(len(test))),y=result['probs'][:,i],marker_color=COLORS[i]))
fig.update_layout(title='Probabilitas prediksi ML pada pertandingan uji (urut waktu)',barmode='stack',
                  xaxis_title='Urutan pertandingan uji',yaxis_title='Probabilitas',yaxis_range=[0,1],
                  paper_bgcolor='#070F1C',plot_bgcolor='#101E31',font=dict(color='#EEF3F9',family='Poppins'),height=370)
st.plotly_chart(fig,use_container_width=True)

preview=test[['date','match','actual']].copy()
preview['Hasil nyata']=preview.actual.map(dict(enumerate(LABELS)))
preview['Prediksi ML']=[LABELS[int(i)] for i in result['probs'].argmax(axis=1)]
preview['Keyakinan tertinggi']=[f'{p.max()*100:.1f}%' for p in result['probs']]
st.dataframe(preview[['date','match','Hasil nyata','Prediksi ML','Keyakinan tertinggi']].tail(30),hide_index=True,use_container_width=True)

with st.expander('Apa yang dipelajari model dan apa batasannya?'):
    st.markdown('**Fitur:** rata-rata gol dicetak, kebobolan, dan poin per pertandingan dari riwayat masing-masing tim; jumlah pertandingan dalam jendela. **Model:** StandardScaler + LogisticRegression dengan regularisasi. **Uji:** pembagian berdasarkan tanggal, bukan acak. **Baseline:** proporsi hasil kandang/seri/tandang dari data pelatihan. **Brier score:** rata-rata jumlah kuadrat selisih probabilitas dengan hasil nyata; lebih kecil lebih baik. **Batasan:** data StatsBomb Open Data tidak lengkap untuk semua musim, ukuran sampel bisa kecil, tidak ada cedera/susunan pemain, belum diuji lintas kompetisi, belum ada kalibrasi probabilitas. Jangan digunakan untuk taruhan.')
