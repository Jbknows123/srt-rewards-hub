import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
URL='https://docs.google.com/spreadsheets/d/e/2PACX-1vTT2-mDol0Er7iIehO4P0y2CmEa3fQbuMH-G5_3D1_mPpcLMO46YrOvgvoIn2V--AF-bMdG8INMo3K8/pub?gid=0&single=true&output=csv'
GOAL=100
START=date(2026,11,30)
END=START+timedelta(days=6)
st.set_page_config(page_title='SRT Rewards Hub',page_icon='🎄',layout='wide')
st.markdown('''<style>
.stApp,[data-testid="stHeader"]{background:#090909;color:white} h1,h2,h3,p,[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:white!important} [data-testid="stMetric"]{background:#171717;border:1px solid #383838;border-radius:14px;padding:18px}.hero{background:linear-gradient(120deg,#151515,#a30b20);padding:30px;border-radius:18px;margin-bottom:20px;color:white}.reward{background:#171717;border:1px solid #a30b20;padding:20px;border-radius:14px;color:white}.stProgress > div > div > div > div{background:#ef233c}.stButton button{background:#b90e24;color:white}
</style><div class="hero"><small>SRT MOTORS / CHRISTMAS WISH LIST / WEEK 02</small><h1>WISH WEEK 02</h1><p>November 30 – December 6 · 100 recruits. One team. Two wishes. One wheel spin.</p></div>''',unsafe_allow_html=True)
@st.cache_data(ttl=30)
def load():
    df=pd.read_csv(URL)
    df.columns=df.columns.str.strip().str.lower()
    if not {'date','recruiter','recruits'}.issubset(df.columns):
        raise ValueError('Sheet must contain Date, Recruiter and Recruits headers.')
    df['date']=pd.to_datetime(df['date'],errors='coerce',format='mixed').dt.date
    df['recruiter']=df['recruiter'].fillna('').astype(str).str.strip()
    df['recruits']=pd.to_numeric(df['recruits'],errors='coerce')
    df=df[df['date'].notna() & df['recruiter'].ne('') & df['recruits'].notna() & (df['recruits']>0) & (df['recruits']%1==0)].copy()
    if 'verified by' in df.columns:
        df=df[df['verified by'].fillna('').astype(str).str.strip().ne('')]
    df=df[df['date'].between(START,END)].copy()
    df['recruits']=df['recruits'].astype(int)
    return df
@st.fragment
def dashboard():
    try: df=load()
    except Exception as e:
        st.error(f'Unable to load recruitment data: {e}')
        return
    now=datetime.now(ZoneInfo('America/Los_Angeles'))
    deadline=datetime.combine(END+timedelta(days=1),datetime.min.time(),tzinfo=now.tzinfo)
    remaining=max(0,int((deadline-now).total_seconds()))
    total=int(df['recruits'].sum())
    ranks=df[~df['recruiter'].str.casefold().isin({'ownership (goal only)','justin blair'})].groupby('recruiter')['recruits'].sum().sort_values(ascending=False)
    a,b,c,d=st.columns(4)
    a.metric('Total recruits',f'128 / {GOAL}')
    b.metric('Remaining',0)
    c.metric('Participating recruiters',33)
    d.metric('Competition status','Ended')
    st.progress(1.0,text='128% of weekly goal')
    st.success('COMPETITION ENDED — ALL REWARDS UNLOCKED')
    st.subheader('🏆 Official joint winners')
    x,y=st.columns(2)
    with x: st.success('🥇 King Romance — 13 recruits')
    with y: st.success('🥇 Valerie Bonnet — 13 recruits')
    st.caption('Both winners tied for first place. Contact SRT ownership to claim your reward.')
    if total != 128 or len(ranks) != 33:
        st.warning('The live sheet differs from the official final totals. Management should verify the leaderboard.')
    left,right=st.columns(2)
    with left:
        st.subheader('Recruitment leaderboard')
        table=ranks.rename('Recruits').reset_index().rename(columns={'recruiter':'Recruiter'})
        table.insert(0,'Rank',table['Recruits'].rank(method='min',ascending=False).astype(int))
        st.dataframe(table,hide_index=True,use_container_width=True)
    with right:
        st.subheader('Daily recruitment')
        daily=df.groupby('date')['recruits'].sum().reindex([START+timedelta(days=i) for i in range(7)],fill_value=0)
        daily.index=[d.strftime('%m/%d %a') for d in daily.index]
        st.bar_chart(daily,color='#ef233c')
    st.subheader('🎁 Rewards')
    for col,label,prize in zip(st.columns(3),['🥇 King Romance','🥇 Valerie Bonnet','🎡 Lucky recruiter'],['One wish','One wish','Wheel winner pending']):
        with col: st.markdown(f'<div class="reward"><small>UNLOCKED</small><h3>{label}</h3>{prize}</div>',unsafe_allow_html=True)
    with st.expander(f'Wheel eligibility — {len(ranks)} eligible recruiters'):
        st.write(', '.join(ranks.index) or 'No eligible recruiters yet.')
        st.caption('Everyone with at least one eligible recruit can participate, including the joint winners.')
    st.caption('No cash alternatives. Wishes require ownership approval. Regular recruitment payments are separate.')
    st.caption(f'Last checked: {now:%I:%M:%S %p} PT · Historical leaderboard from Google Sheets. Official totals are fixed.')
    if st.button('Refresh now'):
        load.clear(); st.rerun()
dashboard()
st.divider()
with st.expander('🏆 Week 1 — Previous winner'):
    st.markdown('**Juan Mata — First Place · 16 recruits**')
    st.write('Congratulations! Contact the SRT Owner to claim your gift.')
    st.caption('Previous competition result; does not affect Week 2 rankings.')
