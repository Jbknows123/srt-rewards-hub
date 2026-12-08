
import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

URL = 'https://docs.google.com/spreadsheets/d/e/2PACX-1vTT2-mDol0Er7iIehO4P0y2CmEa3fQbuMH-G5_3D1_mPpcLMO46YrOvgvoIn2V--AF-bMdG8INMo3K8/pub?gid=0&single=true&output=csv'

GOAL = 100
START = date(2026, 12, 7)
END = date(2026, 12, 13)

st.set_page_config(
    page_title='SRT Rewards Hub',
    page_icon='🎄',
    layout='wide'
)

st.markdown('''
<style>
.stApp,[data-testid="stHeader"] {
    background:#090909;
    color:white;
}
h1,h2,h3,p,[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color:white!important;
}
[data-testid="stMetric"] {
    background:#171717;
    border:1px solid #383838;
    border-radius:14px;
    padding:18px;
}
.hero {
    background:linear-gradient(120deg,#151515,#a30b20);
    padding:30px;
    border-radius:18px;
    margin-bottom:20px;
    color:white;
}
.reward {
    background:#171717;
    border:1px solid #a30b20;
    padding:20px;
    border-radius:14px;
    color:white;
}
.stProgress > div > div > div > div {
    background:#ef233c;
}
.stButton button {
    background:#b90e24;
    color:white;
}
</style>

<div class="hero">
<small>SRT MOTORS / CHRISTMAS WISH LIST / WEEK 03</small>
<h1>WISH WEEK 03</h1>
<p>December 7 – December 13 · 100 recruits. One team. Two wishes. One wheel spin.</p>
</div>
''', unsafe_allow_html=True)


@st.cache_data(ttl=30)
def load():
    df = pd.read_csv(URL)
    df.columns = df.columns.str.strip().str.lower()

    if not {'date', 'recruiter', 'recruits'}.issubset(df.columns):
        raise ValueError(
            'Sheet must contain Date, Recruiter and Recruits headers.'
        )

    df['date'] = pd.to_datetime(
        df['date'],
        errors='coerce',
        format='mixed'
    ).dt.date

    df['recruiter'] = (
        df['recruiter']
        .fillna('')
        .astype(str)
        .str.strip()
    )

    df['recruits'] = pd.to_numeric(
        df['recruits'],
        errors='coerce'
    )

    df = df[
        df['date'].notna()
        & df['recruiter'].ne('')
        & df['recruits'].notna()
        & (df['recruits'] > 0)
        & (df['recruits'] % 1 == 0)
    ].copy()

    if 'verified by' in df.columns:
        df = df[
            df['verified by']
            .fillna('')
            .astype(str)
            .str.strip()
            .ne('')
        ]

    # Sheet1 contains only the active competition.
    # Do not filter by recruitment date.
    df['recruits'] = df['recruits'].astype(int)

    return df


@st.fragment(run_every=30)
def dashboard():

    try:
        df = load()
    except Exception as e:
        st.error(f'Unable to load recruitment data: {e}')
        return

    now = datetime.now(ZoneInfo('America/Los_Angeles'))

    deadline = datetime.combine(
        END + timedelta(days=1),
        datetime.min.time(),
        tzinfo=now.tzinfo
    )

    remaining = max(
        0,
        int((deadline - now).total_seconds())
    )

    days, seconds = divmod(remaining, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    ended = remaining == 0
    total = int(df['recruits'].sum())
    unlocked = total >= GOAL

    ranks = (
        df[
            ~df['recruiter'].str.casefold().isin({
                'ownership (goal only)',
                'justin blair'
            })
        ]
        .groupby('recruiter')['recruits']
        .sum()
        .sort_values(ascending=False)
    )

    a, b, c, d = st.columns(4)

    a.metric('Total recruits', f'{total} / {GOAL}')
    b.metric('Remaining recruits', max(0, GOAL - total))
    c.metric('Participating recruiters', len(ranks))
    d.metric('Competition status', 'Ended' if ended else 'Active')

    st.progress(
        min(total / GOAL, 1.0),
        text=f'{total / GOAL:.0%} of weekly goal'
    )

    if ended:
        st.info('COMPETITION ENDED — Awaiting official results')
    else:
        st.markdown(
            f'### ⏳ Time remaining: {days}d {hours}h {minutes}m'
        )

    if unlocked:
        st.success('🎉 ALL REWARDS UNLOCKED — 100 RECRUITS REACHED!')
    else:
        st.info(
            f'🎁 {max(0, GOAL-total)} more recruits needed to unlock rewards.'
        )

    st.subheader('🏆 Current leaders')

    leaders = list(ranks.items())
    x, y = st.columns(2)

    with x:
        if len(leaders) >= 1:
            name, count = leaders[0]
            st.success(f'🥇 {name} — {count} recruits')
        else:
            st.info('🥇 First place — Available')

    with y:
        if len(leaders) >= 2:
            name, count = leaders[1]
            st.success(f'🥈 {name} — {count} recruits')
        else:
            st.info('🥈 Second place — Available')

    if ranks.duplicated(keep=False).any():
        st.caption(
            'Tied positions are provisional. Ownership confirms final winners.'
        )

    left, right = st.columns(2)

    with left:
        st.subheader('Recruitment leaderboard')

        table = (
            ranks.rename('Recruits')
            .reset_index()
            .rename(columns={'recruiter': 'Recruiter'})
        )

        table.insert(
            0,
            'Rank',
            table['Recruits']
            .rank(method='min', ascending=False)
            .astype(int)
        )

        st.dataframe(
            table,
            hide_index=True,
            use_container_width=True
        )

    with right:
        st.subheader('Daily recruitment')

        first_day = START

        if not df.empty:
            first_day = min(START, df['date'].min())

        last_day = END

        if not df.empty:
            last_day = max(END, df['date'].max())

        dates = pd.date_range(first_day, last_day).date

        daily = (
            df.groupby('date')['recruits']
            .sum()
            .reindex(dates, fill_value=0)
        )

        daily.index = [
            d.strftime('%m/%d %a') for d in daily.index
        ]

        st.bar_chart(daily, color='#ef233c')

    st.subheader('🎁 Rewards')

    reward_status = 'UNLOCKED' if unlocked else 'LOCKED'

    for col, label, prize in zip(
        st.columns(3),
        [
            '🥇 First Place',
            '🥈 Second Place',
            '🎡 Lucky Recruiter'
        ],
        [
            'One wish',
            'One wish',
            'One lucky wheel winner'
        ]
    ):
        with col:
            st.markdown(
                f'''
                <div class="reward">
                <small>{reward_status}</small>
                <h3>{label}</h3>
                {prize}
                </div>
                ''',
                unsafe_allow_html=True
            )

    with st.expander(
        f'🎡 Wheel eligibility — {len(ranks)} eligible recruiters'
    ):
        st.write(
            ', '.join(ranks.index)
            or 'No eligible recruiters yet.'
        )

        st.caption(
            'Everyone with at least one eligible recruit can participate, including the top two recruiters.'
        )

    st.caption(
        'No cash alternatives. Wishes require ownership approval. Regular recruitment payments are separate.'
    )

    st.caption(
        f'Last checked: {now:%I:%M:%S %p} PT · Live recruitment data from Google Sheets.'
    )

    if st.button('Refresh now'):
        load.clear()
        st.rerun()


dashboard()

st.divider()

st.subheader('🏆 SRT Hall of Fame')

with st.expander('🎄 Week 2 — November 30 to December 6'):

    st.success('128 total recruits — All rewards unlocked')

    st.markdown('**🥇 King Romance — 13 recruits**')
    st.markdown('**🥇 Valerie Bonnet — 13 recruits**')
    st.markdown('**🎡 Lucky Recruiter — Kris Cage**')

    st.caption(
        'Official previous competition results. These do not affect Week 3 rankings.'
    )

with st.expander('🎄 Week 1 — Previous winner'):

    st.markdown('**🥇 Juan Mata — 16 recruits**')

    st.caption(
        'Official Week 1 result. Does not affect current rankings.'
    )
