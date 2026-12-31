"""ZicZac Predict AI Worldwide: free Streamlit UI, live API, walk-forward validation."""
import streamlit as st
import site_reload
site_reload.apply()  # a merged update is used straight away, without a reboot
import matchday_site
from private_access import require_access

# Public website release: isolated remote data sync and result freshness display (13 Dec 2026).
# Visitors get the website in matchday_site.py. The research pages below run
# only where ZICZAC_STUDIO=1 is set, which is how the GitHub checks use them.
_studio = matchday_site.studio_enabled()
st.set_page_config(page_title='ZicZac Predict AI', page_icon='app/static/icon.svg', layout='wide',
                   initial_sidebar_state='auto' if _studio else 'collapsed')
_access_gate_enabled = require_access(st)  # Optional secret-backed password, before any data or private UI
if st.query_params.get('view') == 'storage':  # the owner's storage page: its own password, never part of the website's data
    import archive_admin_ui
    archive_admin_ui.render(st)
    st.stop()
if st.query_params.get('view') == 'compare':  # the owner's private comparison of the engines, behind the same password
    import v65_1_page
    v65_1_page.render(st)
    st.stop()
if not _studio:
    matchday_site.render(st)
    st.stop()

from sydney_display import sydney_timestamp
from datetime import datetime, timedelta, timezone
from itertools import combinations
import os
import json
import pandas as pd
import pycountry
from data import competitions, fixtures, history, get_json
from api_football import get_fixtures as secondary_fixtures, get_history as secondary_history, supported_codes
from worldwide import worldwide, SYDNEY

def sydney_kickoff(value, fmt='%d %b %Y, %I:%M %p'):
    """Display UTC kickoff in Australia/Sydney with automatic daylight savings."""
    try:
        parsed=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        if parsed.tzinfo is None:
            parsed=parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(SYDNEY).strftime(fmt)+' Sydney'
    except (ValueError,TypeError):
        return 'Kickoff unavailable'

from global_fixtures import global_fixtures
from sportmonks import sportmonks_fixtures
from forecast_model import predict as _versioned_predict
from history_pipeline import load_evidence

def predict(*args, **kwargs):
    kwargs.setdefault('variant', globals().get('_forecast_variant','baseline'))
    return _versioned_predict(*args, **kwargs)
from live_scores import live_predicted_scores
from featured_match import choose_feature
from team_news import pre_match_report
from worldwide_model import model_worldwide
from advanced import backtest, summarize_backtest, ranked_double_chance, five_two_leg_doubles, context_review
from history_store import connect, save_predictions, reconcile, load
from double_tracker import save as save_double_snapshot, settle as settle_doubles
from double_score_selection import select_diversified, score_coverage
from smart_double_ai import rank_pairs, five_doubles, pair_issue
from dashboard_ui import (header_html, studio_css, sync_location, navigate,
                          open_double_mode, sync_double_mode, fallback_competitions)

st.markdown("""<style>
:root{color-scheme:dark}
.block-container{max-width:1200px;padding-top:1rem;padding-bottom:5rem}
h1,h2,h3{letter-spacing:-.035em}
[data-testid="stMetric"]{background:linear-gradient(135deg,#101c39,#1d1940);padding:15px;border:1px solid #36486b;border-radius:18px}
.stButton button,.stDownloadButton button{border-radius:14px;min-height:44px}
[data-testid="stTabs"] button{white-space:nowrap}
@media(max-width:680px){
.block-container{padding-left:.75rem;padding-right:.75rem;padding-top:.7rem}
h1{font-size:1.7rem!important}
h2{font-size:1.3rem!important}
[data-testid="stHorizontalBlock"]{flex-wrap:wrap;gap:.5rem}
[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:135px;flex:1 1 45%}
[data-testid="stMetric"]{padding:12px}
[data-testid="stMetricValue"]{font-size:1.45rem}
[data-testid="stTabs"] [role="tablist"]{overflow-x:auto}
.stDataFrame{max-width:100%;overflow-x:auto}
}
/* Illustrated football stadium, floodlights and pitch behind the dashboard. */
[data-testid="stAppViewContainer"]{
 background-image:linear-gradient(180deg,rgba(4,10,25,.63),rgba(5,10,22,.84) 52%,rgba(5,10,22,.91)),url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%201440%201000%22%20preserveAspectRatio%3D%22xMidYMid%20slice%22%3E%0A%3Cdefs%3E%0A%3ClinearGradient%20id%3D%22sky%22%20x2%3D%220%22%20y2%3D%221%22%3E%3Cstop%20stop-color%3D%22%23071226%22%2F%3E%3Cstop%20offset%3D%22.68%22%20stop-color%3D%22%230b1930%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%23071422%22%2F%3E%3C%2FlinearGradient%3E%0A%3CradialGradient%20id%3D%22light%22%3E%3Cstop%20stop-color%3D%22%23d5ecff%22%20stop-opacity%3D%22.75%22%2F%3E%3Cstop%20offset%3D%22.15%22%20stop-color%3D%22%236bb8ff%22%20stop-opacity%3D%22.23%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%234b9dff%22%20stop-opacity%3D%220%22%2F%3E%3C%2FradialGradient%3E%0A%3ClinearGradient%20id%3D%22pitch%22%20x2%3D%220%22%20y2%3D%221%22%3E%3Cstop%20stop-color%3D%22%230a3b3e%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%23071c2c%22%2F%3E%3C%2FlinearGradient%3E%0A%3C%2Fdefs%3E%0A%3Crect%20width%3D%221440%22%20height%3D%221000%22%20fill%3D%22url(%23sky)%22%2F%3E%0A%3Cpath%20d%3D%22M0%20390%20Q720%20110%201440%20390%20L1440%20750%20Q720%20570%200%20750Z%22%20fill%3D%22%230c1b35%22%20stroke%3D%22%2328466b%22%20stroke-width%3D%228%22%2F%3E%0A%3Cpath%20d%3D%22M0%20475%20Q720%20225%201440%20475%20M0%20545%20Q720%20305%201440%20545%20M0%20615%20Q720%20395%201440%20615%22%20fill%3D%22none%22%20stroke%3D%22%235476a1%22%20stroke-opacity%3D%22.24%22%20stroke-width%3D%2215%22%20stroke-dasharray%3D%228%2016%22%2F%3E%0A%3Cpath%20d%3D%22M0%20710%20Q720%20580%201440%20710%20L1440%201000%20H0Z%22%20fill%3D%22url(%23pitch)%22%2F%3E%0A%3Cpath%20d%3D%22M0%20800%20Q720%20690%201440%20800%20M720%20745%20V1000%20M510%20840%20Q720%20780%20930%20840%20Q1000%20885%20930%20930%20Q720%20980%20510%20930%20Q440%20885%20510%20840%22%20fill%3D%22none%22%20stroke%3D%22%238ee7dd%22%20stroke-opacity%3D%22.23%22%20stroke-width%3D%225%22%2F%3E%0A%3Cpath%20d%3D%22M0%20980%20Q720%20835%201440%20980%22%20fill%3D%22none%22%20stroke%3D%22%238ee7dd%22%20stroke-opacity%3D%22.16%22%20stroke-width%3D%226%22%2F%3E%0A%3Ccircle%20cx%3D%22125%22%20cy%3D%22205%22%20r%3D%22350%22%20fill%3D%22url(%23light)%22%2F%3E%3Ccircle%20cx%3D%221315%22%20cy%3D%22205%22%20r%3D%22350%22%20fill%3D%22url(%23light)%22%2F%3E%0A%3Cg%20fill%3D%22%23d9efff%22%20opacity%3D%22.55%22%3E%3Crect%20x%3D%2270%22%20y%3D%22165%22%20width%3D%22110%22%20height%3D%2217%22%20rx%3D%225%22%2F%3E%3Crect%20x%3D%221260%22%20y%3D%22165%22%20width%3D%22110%22%20height%3D%2217%22%20rx%3D%225%22%2F%3E%3C%2Fg%3E%0A%3Cg%20stroke%3D%22%2392c9ff%22%20stroke-opacity%3D%22.13%22%20stroke-width%3D%223%22%3E%3Cpath%20d%3D%22M110%20185%20L0%20770%20M150%20185%20L460%20840%20M1280%20185%20L980%20840%20M1340%20185%20L1440%20770%22%2F%3E%3C%2Fg%3E%0A%3C%2Fsvg%3E")!important;
 background-position:center top!important;
 background-size:cover!important;
 background-repeat:no-repeat!important;
 background-attachment:fixed!important;
}
[data-testid="stAppViewContainer"]::before{
 background:linear-gradient(90deg,transparent,rgba(45,108,170,.045) 50%,transparent)!important;
}
[data-testid="stMainBlockContainer"]{position:relative;z-index:1}
@media(max-width:680px){
 [data-testid="stAppViewContainer"]{background-position:center top!important;background-attachment:scroll!important;background-size:auto 100vh!important}
}

/* Football stadium atmosphere: CSS-only, fast and readable on phones. */
[data-testid="stAppViewContainer"]{
 background-color:#070e1e;
 background-image:
 radial-gradient(ellipse 68% 25% at 50% 0%,rgba(40,126,255,.28),transparent 85%),
 radial-gradient(ellipse 42% 30% at 95% 24%,rgba(131,56,232,.16),transparent 90%),
 radial-gradient(ellipse 44% 30% at 0% 55%,rgba(13,157,170,.10),transparent 90%),
 linear-gradient(180deg,#08152d 0%,#080d1b 48%,#090e1d 100%);
 background-attachment:fixed;
}
[data-testid="stAppViewContainer"]::before{
 content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
 background:repeating-linear-gradient(110deg,transparent 0 110px,rgba(100,167,255,.025) 111px,transparent 113px);
}
[data-testid="stHeader"]{background:rgba(7,14,30,.78);backdrop-filter:blur(14px)}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#101c36,#101326)}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px}
[data-testid="stMetric"]{
 background:linear-gradient(140deg,rgba(22,46,86,.95),rgba(29,20,62,.95))!important;
 box-shadow:0 8px 26px rgba(0,0,0,.18),inset 0 1px rgba(152,191,255,.12);
 border:1px solid rgba(107,140,213,.30)!important;
}
div[data-testid="stExpander"],div[data-testid="stForm"]{
 border-radius:18px;border-color:rgba(102,139,210,.3);
 background:rgba(11,21,43,.55);
}
div[data-testid="stTabs"] [role="tab"][aria-selected="true"]{color:#b7a2ff}
div[data-testid="stTabs"] [role="tablist"]{border-bottom-color:rgba(123,151,216,.25)}
.stButton button[kind="primary"],.stDownloadButton button{
 background:linear-gradient(120deg,#5145d9,#7d37d7);
 border:1px solid rgba(176,160,255,.35);color:white;
 box-shadow:0 5px 18px rgba(88,68,214,.18);
}
[data-testid="stMarkdownContainer"] a{color:#8fcaff}
@media(max-width:680px){
 [data-testid="stAppViewContainer"]{background-attachment:scroll}
 [data-testid="stMetric"]{box-shadow:none}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}

</style>""",unsafe_allow_html=True)
st.markdown(studio_css(),unsafe_allow_html=True)
_hero_slot=st.empty()
# Native button navigation: each tap changes a single session-state route.
# Buttons avoid the iPhone radio-label behaviour that looked selectable but did not navigate.
nav_items=[('🏠','Home','home'),('💎','Pro Five Doubles','v47'),('🥇','Top Score','topscore'),('🧮','V43 Forecast','v43'),('📋','V45 Data','v45'),('🎯','Daily Prediction','predict'),('🔗','Five Doubles','doubles'),('🤖','AI Five-Double','ai_five'),('⚙️','24/7 Bot','autobot'),('🧠','Deep Research','deep'),('🎯','Single 50+ Odds','single50'),('📐','Model Benchmark','benchmark'),('🧪','Advanced Quality','quality'),('📊','History','archive'),('✅','Performance','finished'),('🔒','Private Access','private'),('☰','More','more')]
sync_location(st.session_state, st.query_params)
def _navigate_to(page):
    navigate(st.session_state, st.query_params, page)
def _open_double_mode(mode):
    open_double_mode(st.session_state, st.query_params, mode)
def _sync_double_mode():
    sync_double_mode(st.session_state, st.query_params)
_hero_slot.markdown(header_html(st.session_state['ziczac_active_page']),unsafe_allow_html=True)
st.markdown("""<style>
/* Large native buttons with clear selected state on mobile. */
div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] button {
    width:100%;min-height:54px;border-radius:13px;
    font-size:clamp(10px,2.5vw,14px);font-weight:750;
    padding:6px 2px;white-space:normal;
}
</style>""",unsafe_allow_html=True)
# Reliable native dropdown for mobile: the ten-column button strip can be too
# narrow to tap on iPhone. This control opens the page immediately on change.
_nav_titles={route:emoji+' '+label for emoji,label,route in nav_items}
def _open_selected_section():
    _navigate_to(st.session_state['zz_section_picker'])
if st.session_state.get('zz_section_picker') != st.session_state['ziczac_active_page']:
    st.session_state['zz_section_picker']=st.session_state['ziczac_active_page']
# Separate, always-visible navigation for the Top Score page (owner's request, 10 Dec 2026).
st.button('🥇 Top Score · one most likely score for every game',key='zz_top_score_nav',
          type='primary',use_container_width=True,
          on_click=_navigate_to,args=('topscore',))
st.selectbox('📍 Open a section',list(_nav_titles),
             format_func=lambda route:_nav_titles[route],
             key='zz_section_picker',on_change=_open_selected_section)
nav_cols=st.columns(len(nav_items),gap='small')
for col,(emoji,label,page) in zip(nav_cols,nav_items):
    with col:
        active=st.session_state['ziczac_active_page']==page
        st.button(emoji+' '+label,key='zz_route_'+page,
                  type='primary' if active else 'secondary',
                  use_container_width=True,
                  on_click=_navigate_to,args=(page,))
view=st.session_state['ziczac_active_page']
# Render the selected page directly beneath navigation, not after the long
# worldwide finder and API settings. This is what makes taps feel responsive.
active_page_slot=st.container()
with active_page_slot:
    if view not in ('v43', 'v45', 'v47', 'topscore'):
        st.info({'home':'🏠 Home dashboard and today’s featured match','predict':'🎯 Upcoming predictions and match analysis','deep':'🧠 Deep Research AI · select a match and run the challenger','single50':'🎯 Single match research · five estimated fair-odds outcomes at 80+','doubles':'🔗 Doubles and exact-score combinations','ai_five':'🤖 Choose two matches and run AI-assisted five-double research','autobot':'🤖 Always-scheduled research bot · verified double accuracy and source checks','benchmark':'📐 Verified model comparison · same-fixture accuracy','quality':'🧪 Advanced source and verification quality','archive':'📊 Prediction accuracy and archive','finished':'🏁 Finished matches · verified hits and misses','private':'🔒 Private access · hosting permissions and password protection','more':'☰ Model methodology and settings'}[view])

if view == 'v43':
    with active_page_slot:
        from v43_ui import render as render_v43
        render_v43(st)
    st.stop()

if view == 'v47':
    with active_page_slot:
        from v47_ui import render as render_v47
        render_v47(st)
    st.stop()

if view == 'topscore':
    with active_page_slot:
        from top_score_ui import render as render_top_score
        render_top_score(st)
    st.stop()

if view == 'v45':
    with active_page_slot:
        from v45_intelligence_ui import render as render_v45
        render_v45(st)
    st.stop()

# The 24/7 bot panel is read-only and does not wait for football APIs.
if view == 'autobot':
    with active_page_slot:
        from continuous_bot_ui import render as render_continuous_bot
        render_continuous_bot(st)
    st.stop()

# The AI Five-Double Studio can run entirely on already-frozen GitHub
# forecasts. Render it immediately on tap, before expensive fixture discovery,
# competition loading or the public football API. Owners may opt in to current
# live feed discovery, which retains the original complete-data path below.
if view == 'ai_five':
    with active_page_slot:
        # Main entrypoint marker deliberately changes on the V25 calendar
        # release. Streamlit Cloud monitors this file for code refreshes.
        # It is also an unambiguous visual check of the deployed build.
        st.caption("V25 CALENDAR · 17 NOV 2026 UPDATE · TODAY & TOMORROW ENABLED")
        st.caption("Fast mode uses existing saved pre-match forecasts and any "
                   "available archived AI opinions. It needs no new football "
                   "data download and does not make paid model requests.")
        _ai_five_live = st.toggle(
            "🌍 Load fresh live fixtures as well (can take longer)",
            value=False, key="zz_ai_five_live_feed",
            help="Turn this on only if you need newly modelled fixtures not "
                 "already present in the frozen research archive.")
        if not _ai_five_live:
            from ai_five_double_ui import render as render_ai_five_double_studio
            render_ai_five_double_studio(st, [], {})
    if not _ai_five_live:
        st.stop()

# Run the benchmark before live fixture/API gates: uploaded verified data is enough.
if view == 'benchmark':
    with active_page_slot:
        from model_benchmark_ui import render as render_model_benchmark
        render_model_benchmark(st)
    st.stop()

# Show the saved advanced quality report before any live/API credential gate.
# Reading the report costs zero provider calls and keeps missing-data warnings visible.
if view == 'quality':
    with active_page_slot:
        from advanced_quality_ui import render as render_advanced_quality
        render_advanced_quality(st)
    st.stop()

# Single-match search runs before primary API key/competition gates so it
# remains usable when football-data.org is unavailable or unselected.
if view == 'single50':
    try:
        _single_key=st.secrets.get('API_FOOTBALL_KEY','') or os.environ.get('API_FOOTBALL_KEY','')
    except Exception:
        _single_key=os.environ.get('API_FOOTBALL_KEY','')
    with active_page_slot:
        from single_match_search_ui import render as render_single_search
        render_single_search(st,_single_key)
    st.stop()

try:key=st.secrets.get('FOOTBALL_DATA_API_KEY','')
except Exception:key=''
key=key or os.environ.get('FOOTBALL_DATA_API_KEY','')
if not key:
    st.info('football-data.org is not configured. API-Football and saved research remain available where configured; new forecasts require verified provider history.')
    st.link_button('Get a free API key','https://www.football-data.org/client/register')
with st.sidebar:
    st.markdown('### ⚽ ZicZac navigation')
    st.caption('Choose a section to open it instantly.')
    for _em, _title, _page in nav_items:
        st.button(_em+' '+_title, key='zz_sidebar_'+_page,
                  type='primary' if view==_page else 'secondary',
                  use_container_width=True,
                  on_click=_navigate_to,args=(_page,))
    st.button('⚡ AI Auto Select',key='zz_sidebar_auto',
              use_container_width=True,on_click=_open_double_mode,
              args=('AI Auto Select',))
    st.button('🎛️ Manual Select',key='zz_sidebar_manual',
              use_container_width=True,on_click=_open_double_mode,
              args=('Manual Select',))
    st.divider()
    st.header('Model settings')
    _score_models = {
        'Market-assisted V8 · daily default': 'archived_market_v8',
        'Evidence Ensemble V8 · form only': 'research_v8',
        'Preserved v6 · original': 'baseline',
        'Fitted Dixon–Coles v7 · research': 'reference_v7',
    }
    _model_choice=st.selectbox('Score model', list(_score_models), key='forecast_model_choice')
    _forecast_variant = _score_models[_model_choice]
    if _forecast_variant == 'archived_market_v8' and view not in ('home', 'predict'):
        _forecast_variant = 'research_v8'
    st.caption('Daily predictions in the five benchmarked European leagues use saved pre-match '
               '1X2 and over/under 2.5 prices when they qualify. '
               'V8 form probabilities cover the remaining fixtures.')
    days=st.slider('Upcoming days',1,14,14)
    st.caption('Fixtures are sorted by kickoff, earliest first. Today and tomorrow are included.')
    max_games=st.slider('Display fixtures',5,80,30,5)
    min_prob=st.slider('Minimum double-chance probability',0.50,0.95,0.65,0.01)
    use_secondary=st.checkbox('Use API-Football Pro for fixtures and historical results',value=True,help='Prioritise your API-Football subscription for supported leagues; requests are cached.')
    if st.button('Refresh football data'):
        st.rerun()
    st.caption('Data cached for 1 hour. Refresh reruns the page without bypassing API cooldowns. Saved snapshots may be older.')
try:secondary_key=st.secrets.get('API_FOOTBALL_KEY','') or os.environ.get('API_FOOTBALL_KEY','')
except Exception:secondary_key=os.environ.get('API_FOOTBALL_KEY','')
try:sportmonks_key=st.secrets.get('THIRD_FOOTBALL_API_KEY','') or os.environ.get('THIRD_FOOTBALL_API_KEY','')
except Exception:sportmonks_key=os.environ.get('THIRD_FOOTBALL_API_KEY','')
st.subheader('🚀 ZicZac Pro · Tomorrow & worldwide predictions')
if secondary_key:
    st.info('API-Football key found. Pro subscription status is not verified here. Select Tomorrow, choose a match, then run Pro analysis to check actual data access.')
else:
    st.warning('API_FOOTBALL_KEY is missing. Configure the existing key in Streamlit Secrets.')
st.subheader('🌍 Worldwide fixtures by Sydney date')
st.caption('Date-first discovery combines API-Football, TheSportsDB and Sportmonks (when configured). Each provider is limited to its subscription coverage.')
choice=st.radio('Fixture date', ['Today','Tomorrow','Next 3 days','Next 7 days','Next 14 days'],horizontal=True,key='prediction_window')
today=datetime.now(SYDNEY).date()
start_day=today+timedelta(days=1) if choice=='Tomorrow' else today
span=3 if choice=='Next 3 days' else 7 if choice=='Next 7 days' else 14 if choice=='Next 14 days' else 1
with st.expander('🌍 Worldwide Match Finder · Tap to search',expanded=False):
    try:
        global_matches,global_errors=worldwide(start_day,span)
        if use_secondary and secondary_key:
            api_matches,api_errors=global_fixtures(secondary_key,start_day,span)
            global_errors+=api_errors
            seen={(m['kickoff'].strftime('%Y-%m-%dT%H:%M'),m['home'].casefold(),m['away'].casefold()) for m in api_matches}
            global_matches=api_matches+[m for m in global_matches if (m['kickoff'].strftime('%Y-%m-%dT%H:%M'),m['home'].casefold(),m['away'].casefold()) not in seen]
            global_matches.sort(key=lambda m:m['kickoff'])
        if sportmonks_key:
            sm_matches,sm_errors=sportmonks_fixtures(sportmonks_key,start_day,span)
            global_errors+=sm_errors
            known={(m['kickoff'].strftime('%Y-%m-%dT%H:%M'),m['home'].casefold(),m['away'].casefold()) for m in global_matches}
            global_matches += [m for m in sm_matches if (m['kickoff'].strftime('%Y-%m-%dT%H:%M'),m['home'].casefold(),m['away'].casefold()) not in known]
            global_matches.sort(key=lambda m:m['kickoff'])
        # Full ISO 3166 country/territory directory, independent of today's
        # fixture API coverage. Keep provider labels that are not ISO countries.
        # Include football-specific national associations and regional
        # competition categories often shown separately in sportsbook menus.
        football_regions={'England','Scotland','Wales','Northern Ireland',
                          'Kosovo','World','International','Europe','Asia',
                          'Africa','North America','South America','Oceania',
                          'CONCACAF','CONMEBOL','AFC','CAF','UEFA'}
        country_options=sorted({c.name for c in pycountry.countries} |
                               football_regions |
                               {str(m.get('country','')).strip() for m in global_matches if m.get('country')},
                               key=str.casefold)
        country=st.selectbox('Country', ['All countries']+country_options,
                             key='finder_country',help='Worldwide country/territory and football-association directory, similar to football competition country menus. This is not a live bet365 feed; fixtures depend on connected providers.')
        term=st.text_input('Search team or league',placeholder='Type a team or competition')
        def _country_matches(provider_country, selected_country):
            if selected_country=='All countries':return True
            if str(provider_country).casefold()==selected_country.casefold():return True
            try:
                a=pycountry.countries.lookup(str(provider_country))
                b=pycountry.countries.lookup(selected_country)
                return a.alpha_2==b.alpha_2
            except LookupError:
                return False
        filtered=[m for m in global_matches if m['kickoff']>datetime.now(timezone.utc)
                  and _country_matches(m.get('country',''),country)
                  and (not term or term.lower() in (m['home']+' '+m['away']+' '+m['league']).lower())]
        st.caption(f'🌍 {len(country_options)} countries, territories and football regions in directory. Fixture availability depends on data coverage.')
        if country!='All countries' and not any(_country_matches(m.get('country',''),country) for m in global_matches):
            st.caption('No fixtures from this country in the current provider response and date range. Try Next 7 days or Next 14 days.')
        st.caption(f'{len(filtered)} returned matches · Sydney time · Results depend on free-plan coverage and API quotas.')
        st.caption('Use Search matches to reveal the fixture list. Select any match to add it to analysis.')
        show_fixtures=st.toggle('🔎 Search matches · Show fixture list',value=False,key='finder_show_results')
        picked_ids=set(st.session_state.get('worldwide_picked_ids', []))
        if show_fixtures:
            if filtered:
                st.caption('Tap a fixture checkbox to select it. Narrow by country or team above.')
                for m in filtered:
                    event_id=str(m['source'])+':'+str(m['id'])
                    selected_now=st.checkbox(f"{m['home']} vs {m['away']} · {m['local']:%a %d %b, %I:%M %p} Sydney · {m['league']} ({m['country']})",value=event_id in picked_ids,key='finder_'+event_id)
                    if selected_now:picked_ids.add(event_id)
                    else:picked_ids.discard(event_id)
            else:
                st.info('No matches returned for these filters. Try another date or search term.')
        else:
            st.info('Match list hidden. Turn on Search matches to browse upcoming fixtures.')
        st.session_state['worldwide_picked_ids']=list(picked_ids)
        if global_errors:st.warning('Some date requests failed: '+'; '.join(global_errors[:3]))
    except Exception as exc:
        st.warning(f'Worldwide free fixture source unavailable: {exc}')
st.divider()
try:
    comps=competitions(key) if key else []
except Exception:
    comps=[]
    st.warning('The football-data.org competition directory is temporarily unavailable. Using the existing API-Football directory; connected provider access still determines available fixtures.')
if not comps:
    comps=fallback_competitions()
    st.caption('Built-in API-Football competition directory. Listing a competition does not imply that fixtures or subscription access are available.')
names={f"{c.get('area',{}).get('name','World')} · {c['name']} ({c['code']})":c['code'] for c in comps}
selected=st.multiselect('Competitions to monitor',list(names),default=[n for n in names if names[n] in ('PL','PD','CL')][:3] or list(names)[:min(3,len(names))])
if not selected:st.info('Choose one or more competitions for statistical modelling. Worldwide fixture discovery above remains available.');st.stop()
if use_secondary and not secondary_key:st.warning('API-Football backup is enabled but API_FOOTBALL_KEY is missing from Secrets.')
if len(selected)>8:st.warning('Select up to eight competitions to protect free-tier API limits.');st.stop()
# Cache provider data across Streamlit widget reruns. This prevents each tap
# from repeating the same network calls for every selected competition.
# Keep a short TTL for fixtures and a longer one for completed history.
@st.cache_data(ttl=900, show_spinner=False, max_entries=128)
def _fast_primary_fixtures(api_key, competition_code, start_date, end_date):
    return fixtures(api_key, competition_code, start_date, end_date)

@st.cache_data(ttl=3600, show_spinner=False, max_entries=128)
def _fast_primary_history(api_key, competition_code):
    return history(api_key, competition_code)

@st.cache_data(ttl=900, show_spinner=False, max_entries=128)
def _fast_secondary_fixtures(api_key, competition_code, day, horizon):
    return secondary_fixtures(api_key, competition_code, day, horizon)

@st.cache_data(ttl=3600, show_spinner=False, max_entries=128)
def _fast_secondary_history(api_key, competition_code, day):
    return secondary_history(api_key, competition_code, day)

now=datetime.now(timezone.utc)
rows=[];histories={};errors=[];fixture_counts=[]
_evidence_cache={}
def _primary_evidence_get(path,with_metadata=False):
    return get_json(path,key,with_metadata=with_metadata)
with st.spinner('Collecting fixtures and completed results...'):
    for name in selected:
        code=names[name]
        upcoming=[];past=[];source='football-data.org'
        if key:
            try:
                upcoming=_fast_primary_fixtures(key,code,(now.date()-timedelta(days=1)).isoformat(),(now.date()+timedelta(days=15)).isoformat())
            except Exception as e:
                errors.append(f'{name}: primary fixtures unavailable ({e})')
            try:
                past=_fast_primary_history(key,code)
            except Exception as e:
                errors.append(f'{name}: primary historical data unavailable ({e})')
        # Prefer API-Football Pro data over the older provider.
        if use_secondary and secondary_key and code in supported_codes():
            try:
                pro_upcoming=_fast_secondary_fixtures(secondary_key,code,now,14)
                pro_past=_fast_secondary_history(secondary_key,code,now)
                if pro_upcoming:
                    upcoming=pro_upcoming
                    source='API-Football Pro'
                if pro_past and (source=='API-Football Pro' or not past):
                    past=pro_past
            except Exception as e:
                errors.append(f'{name}: API-Football Pro unavailable ({e})')
        histories[name]=past
        visible=0
        for m in upcoming:
            kickoff=m.get('utcDate','')
            if not kickoff or kickoff < now.isoformat().replace('+00:00','Z'):continue
            if kickoff > (now+timedelta(days=days)).isoformat().replace('+00:00','Z'):continue
            visible+=1
            has_teams=bool((m.get('homeTeam') or {}).get('id') and (m.get('awayTeam') or {}).get('id'))
            matching_past=[x for x in past if x.get('provider','football-data.org')==m.get('provider','football-data.org')]
            try:
                evidence=load_evidence(m,as_of=datetime.now(timezone.utc),api_key=secondary_key,primary_get=_primary_evidence_get,cache=_evidence_cache) if has_teams else None
                result=predict(evidence['fixture'],evidence['history'],league_history=evidence['league_history']) if evidence else None
            except Exception:
                result=None;evidence=None
            rows.append({'league':name,'fixture':m,'result':result,'kickoff':kickoff,'evidence':evidence,'past':evidence['history'] if evidence else matching_past})
        fixture_counts.append({'Competition':name,'Source':source,'API scheduled fixtures':len(upcoming),'Within selected time window':visible})
rows.sort(key=lambda r:r['kickoff'])
# Combine date-first discovery with statistically modelled fixtures.
# Do not equate team IDs across providers or invent model results.
worldwide_rows=[]
try:
    worldwide_rows=global_matches
except NameError:
    pass
def normalized_team(name):
    import re
    return re.sub(r'[^a-z0-9]+','',str(name).casefold())
model_index={}
for r in rows:
    m=r['fixture']
    try:
        utc_day=r['kickoff'][:10]
        identity=(utc_day,normalized_team(m['homeTeam']['name']),normalized_team(m['awayTeam']['name']))
        model_index[identity]=r
    except (KeyError,TypeError):
        continue
discoverable=[]
for m in worldwide_rows:
    identity=(m['kickoff'].strftime('%Y-%m-%d'),normalized_team(m['home']),normalized_team(m['away']))
    match=model_index.get(identity)
    if match is None:
        # Also match by Sydney calendar date to avoid UTC midnight boundary mismatches.
        for r in rows:
            f=r['fixture']
            if (normalized_team(f['homeTeam']['name'])==normalized_team(m['home']) and
                normalized_team(f['awayTeam']['name'])==normalized_team(m['away']) and
                abs((datetime.fromisoformat(r['kickoff'].replace('Z','+00:00'))-m['kickoff']).total_seconds())<7200):
                match=r
                break
    discoverable.append({'name':f"{m['home']} vs {m['away']} · {m['local']:%d %b %I:%M %p} Sydney · {m['league']}",
                         'model':match,'event':m})

# Automatically research all provider-compatible discovered fixtures for the
# selected date. Cached per fixture across reruns and sessions to limit API use.
@st.cache_data(ttl=1800,show_spinner=False)
def _cached_pro_worldwide(key, event, model_variant):
    return model_worldwide(key,event,model_variant=model_variant)

# Reuse provider-derived evidence for 30 minutes instead of rerunning
# potentially expensive league-history and context calls each minute.
_model_cache_version='shared-evidence-v2:'+_forecast_variant+':'+str(int(datetime.now(timezone.utc).timestamp()//1800))
if st.session_state.get('worldwide_model_version') != _model_cache_version:
    st.session_state['worldwide_models']={}
    st.session_state['worldwide_model_version']=_model_cache_version
_auto_cache=st.session_state.setdefault('worldwide_models',{})
_auto_pending=[item for item in discoverable
               if item['name'] not in _auto_cache
               and not (item.get('model') and item['model'].get('result'))
               and item['event'].get('source')=='API-Football']
if secondary_key and _auto_pending and view not in ('ai_five',):
    # AI Five-Double has its own explicit date-scoped search. Do not burn
    # scarce API quota on unrelated worldwide modelling before that search.
    # Other pages model only a small batch, with 30-minute shared caching.
    _auto_limit=3
    with st.spinner(f'Automatically researching {min(len(_auto_pending),_auto_limit)} worldwide matches using Pro…'):
        for _item in _auto_pending[:_auto_limit]:
            _row,_error=_cached_pro_worldwide(secondary_key,_item['event'],_forecast_variant)
            _auto_cache[_item['name']]={'row':_row,'error':_error}
    if len(_auto_pending)>_auto_limit:
        st.caption(f'Pro research completed its first batch; {len(_auto_pending)-_auto_limit} fixtures remain for the next batch to protect response time and API quota.')
elif not secondary_key:
    st.warning('Automatic Pro research requires API_FOOTBALL_KEY in Streamlit Secrets.')
# Allow the user to select fixtures explicitly; no match is invented.
# Add every successfully researched worldwide fixture to the shared prediction pool.
# This makes Pro results available to prediction cards and doubles, not just the explorer.
for _item in discoverable:
    _name=_item['name']
    _cached=st.session_state.get('worldwide_models',{}).get(_name,{})
    _model=_cached.get('row') or _item.get('model')
    if _model and _model.get('result') and not any(
        x['fixture'].get('provider')==_model['fixture'].get('provider') and
        x['fixture'].get('id')==_model['fixture'].get('id') for x in rows):
        rows.append(_model)
rows.sort(key=lambda r:r['kickoff'])
# Home's tomorrow feature must not depend on the currently selected Today
# filter. Fetch tomorrow's Pro fixtures independently (API request cached).
if secondary_key and st.session_state.get('ziczac_active_page','home')=='home':
    try:
        _feature_events,_feature_errors=global_fixtures(secondary_key,today+timedelta(days=1),1)
        _feature_attempts=0
        for _event in _feature_events:
            _fixture=_event.get('fixture') or {}
            _id=_fixture.get('id')
            if any(r['fixture'].get('provider')=='API-Football' and
                   r['fixture'].get('id')==_id and r.get('result') for r in rows):
                continue
            _feature_key='featured:'+str(_id)
            if _feature_key not in _auto_cache and _feature_attempts<8:
                with st.spinner('Finding tomorrow’s best Pro prediction…'):
                    _r,_err=_cached_pro_worldwide(secondary_key,_event,_forecast_variant)
                _auto_cache[_feature_key]={'row':_r,'error':_err}
                _feature_attempts+=1
            _r=_auto_cache.get(_feature_key,{}).get('row')
            if _r and _r.get('result'):
                rows.append(_r)
        if _feature_errors:
            st.caption('Tomorrow fixture feed: '+str(_feature_errors[0])[:170])
    except Exception as _feature_exc:
        st.caption('Tomorrow Pro fixture research unavailable: '+str(_feature_exc)[:170])
rows.sort(key=lambda r:r['kickoff'])
eligible=[r for r in rows if r.get('result')]
# Populate the large stadium hero with tomorrow's highest-probability
# verified exact-score estimate. This is the same live data used throughout.
_featured, _featured_status = (choose_feature(eligible, st.session_state, secondary_key)
                              if view == 'home' else (None, None))
def fixture_label(r):
    m=r['fixture']
    return f"{m['homeTeam'].get('name','Home')} vs {m['awayTeam'].get('name','Away')} · {sydney_kickoff(r['kickoff'])}"
labels={f"{r['fixture'].get('id')} · {fixture_label(r)}":r for r in eligible}
if view == 'ai_five':
    with active_page_slot:
        st.caption("Live research mode adds newly discovered and modelled "
                   "fixtures to the immutable saved-forecast candidates.")
        from ai_five_double_ui import render as render_ai_five_double_studio
        render_ai_five_double_studio(st, eligible, histories)

if view == 'private':
    with active_page_slot:
        st.subheader('🔒 Private Access')
        st.caption('Protect the real website on iPhone and MacBook. Source-code privacy and website access are separate controls.')
        if _access_gate_enabled:
            st.success('The optional in-app password gate is enabled for this deployment.')
            if st.button('🔐 Lock this session',key='ziczac_logout'):
                st.session_state.pop('ziczac_access_granted',None)
                st.rerun()
        else:
            st.warning('The in-app password gate is NOT enabled. Add ZICZAC_ACCESS_PASSWORD to Streamlit Secrets if you want password protection.')
        st.markdown('**Recommended:** Also restrict your deployed app to your own Streamlit account under Streamlit Community Cloud → app → Settings → Sharing. A private GitHub repository alone does not restrict the website.')
        st.caption('Never put your password or API keys into GitHub source files. App session passwords are not saved to the prediction archive.')
        st.link_button('Open Streamlit Cloud', 'https://share.streamlit.io/', use_container_width=True)

if view == 'deep':
    with active_page_slot:
        # Entry-point wiring is intentional: Community Cloud may keep a
        # cached secondary research_ui module even after GitHub changes.
        # V25 must be visible before optional match lookup and paid AI calls.
        from v25_deep_research_panel import render as render_v25_panel
        st.caption("Deep Research build · V25 Professional Analyst panel")
        render_v25_panel(st)
        from research_ui import render as render_deep_research
        # Preserved single-match models remain separate from the automatic
        # two-fixture V25 study; no original predictions are changed.
        render_deep_research(st, eligible, histories, secondary_key,
                             sydney_kickoff, pre_match_report)


st.subheader('📅 All available fixtures for the selected date')
st.caption('Includes every fixture returned by the connected worldwide feeds, even if no prediction is ready. API coverage is not the same as every football match in existence.')
if discoverable:
    # The compact score columns stay beside the teams, including on mobile.
    # Never show an invented score when verified research has not completed.
    _research_cache=st.session_state.setdefault('worldwide_models',{})
    _ready=0
    def _score_for_fixture(item):
        cached=_research_cache.get(item['name'],{})
        model=cached.get('row') or item.get('model')
        if model and model.get('result'):
            scores=model['result'].get('scores',[])
            if scores:
                h,a,p=scores[0]
                return f"{h}–{a}",f"{p:.1%}",'Model ready'
        return '—','—',(str(cached['error'])[:160] if cached.get('error') else ('Provider unsupported' if item['event'].get('source')!='API-Football' else 'Not researched'))
    if secondary_key:
        st.caption('Pro research starts automatically for available API-Football fixtures. Use the button below to continue any remaining fixtures; provider coverage and quota may limit results.')
        _max_batch=st.select_slider('Fixtures per research batch',options=[5,10,20,40,80],value=10,
                                    key='pro_fixture_batch_size')
        if st.button('⚡ Research scores for available fixtures',key='pro_fixture_batch',type='primary'):
            _pending=[item for item in discoverable if item['name'] not in _research_cache
                      and not (item.get('model') and item['model'].get('result'))
                      and item['event'].get('source')=='API-Football']
            with st.spinner(f'Researching up to {min(_max_batch,len(_pending))} fixtures using Pro…'):
                for item in _pending[:_max_batch]:
                    row,error=_cached_pro_worldwide(secondary_key,item['event'],_forecast_variant)
                    _research_cache[item['name']]={'row':row,'error':error}
            if not _pending:
                st.info('No additional compatible unresearched fixtures in this date range.')
            else:
                st.success(f'Research attempted for {min(_max_batch,len(_pending))} fixtures. Scores appear only when sufficient verified history is available.')
    _all_fixtures=[]
    for item in discoverable:
        _score,_prob,_status=_score_for_fixture(item)
        if _status=='Model ready': _ready+=1
        _all_fixtures.append({'Kickoff (Sydney)':item['event']['local'].strftime('%d %b %I:%M %p'),
                    'Home':item['event']['home'],'Away':item['event']['away'],
                    'Predicted score':_score,'Score probability':_prob,
                    'Research':_status,
                    'League':item['event'].get('league',''),
                    'Country':item['event'].get('country','')})
    st.markdown('**📱 Match predictions · mobile-friendly view**')
    st.caption('Scores and research status are shown directly below each match without horizontal scrolling.')
    for _entry in _all_fixtures:
        _state=_entry['Research']
        _has_score=_state=='Model ready'
        with st.container(border=True):
            st.markdown('**'+str(_entry['Home'])+' vs '+str(_entry['Away'])+'**')
            st.caption(str(_entry['Kickoff (Sydney)'])+' · '+str(_entry['League']))
            _cscore,_cprob=st.columns(2)
            _cscore.metric('Predicted score',_entry['Predicted score'])
            _cprob.metric('Probability',_entry['Score probability'])
            if _has_score:
                st.success('✓ Verified history · model estimate ready')
            elif _state=='Not researched':
                st.info('⏳ Pro research not yet attempted')
            else:
                st.warning('Research: '+str(_state))
    with st.expander('📊 Full fixtures table · additional details',expanded=False):
        st.dataframe(pd.DataFrame(_all_fixtures),hide_index=True,use_container_width=True,
                     column_order=['Home','Away','Predicted score','Score probability','Research','Kickoff (Sydney)','League','Country'],
                     column_config={'Home':st.column_config.TextColumn(width='medium'),
                                    'Away':st.column_config.TextColumn(width='medium'),
                                    'Predicted score':st.column_config.TextColumn(width='small'),
                                    'Score probability':st.column_config.TextColumn(width='small'),
                                    'Research':st.column_config.TextColumn(width='large')},
                     height=min(560,80+len(_all_fixtures)*35))
    st.caption(f"{len(_all_fixtures)} available fixtures · {_ready} with verified score estimates.")
    st.caption('A dash means no modelled score is available yet, not a 0–0 prediction.')
else:
    st.info('No fixtures were returned for the selected date. Check the provider warnings and date range.')
st.subheader('🌍 Worldwide Match Explorer')
st.caption('Research checks available authorised football results feeds. When history is insufficient, the app offers public-web research links. External results are not silently treated as verified model data.')
worldwide_options={item['name']:item for item in discoverable}
# League-first explorer: choose a competition, then inspect its teams and fixtures.
# The date-first provider returns only competitions playing in its narrow date
# window. Keep a stable catalogue of major competitions even during breaks.
# Broad football competition catalogue inspired by the competition categories
# publicly displayed by bet365. This is NOT a live bet365 feed.
major_leagues={
    '🇪🇺 UEFA Champions League':['uefa champions league','champions league','champions league (cl)'],
    '🇪🇺 UEFA Europa League':['uefa europa league','europa league'],
    '🇪🇺 UEFA Conference League':['uefa conference league','conference league'],
    '🇪🇺 UEFA Nations League':['uefa nations league','nations league'],
    '🇪🇺 UEFA European Championship':['uefa euro','european championship','euros'],
    '🌍 FIFA World Cup':['fifa world cup','world cup'],
    '🌍 FIFA Club World Cup':['club world cup'],
    '🌍 World Cup Qualifiers':['world cup qualification','world cup qualifiers','wc qualification'],
    '🌍 Africa Cup of Nations':['africa cup of nations','afcon'],
    '🌎 Copa América':['copa america','copa américa'],
    '🌎 CONCACAF Gold Cup':['gold cup'],
    '🇪🇺 UEFA Women’s Champions League':['womens champions league',"women's champions league",'uwcl'],
    '🏴 English Premier League':['english premier league','premier league','premier league (pl)'],
    '🏴 English Championship':['efl championship','championship','championship (elc)'],
    '🏴 English League One':['league one','efl league one'],
    '🏴 English League Two':['league two','efl league two'],
    '🏴 FA Cup':['fa cup'],
    '🏴 EFL Cup':['efl cup','carabao cup','league cup'],
    '🏴 Women’s Super League':['womens super league',"women's super league",'wsl'],
    '🏴 Scottish Premiership':['scottish premiership','scottish premier league'],
    '🏴 Scottish Championship':['scottish championship'],
    '🏴 Scottish Cup':['scottish cup'],
    '🇪🇸 La Liga':['la liga','laliga','primera division','primera división'],
    '🇪🇸 Segunda División':['segunda division','segunda división','laliga 2','la liga 2'],
    '🇪🇸 Copa del Rey':['copa del rey'],
    '🇩🇪 Bundesliga':['bundesliga','bundesliga (bl1)'],
    '🇩🇪 2. Bundesliga':['2. bundesliga','bundesliga 2','2 bundesliga'],
    '🇩🇪 DFB-Pokal':['dfb pokal','dfb-pokal'],
    '🇮🇹 Serie A':['serie a','serie a (sa)'],
    '🇮🇹 Serie B':['serie b'],
    '🇮🇹 Coppa Italia':['coppa italia'],
    '🇫🇷 Ligue 1':['ligue 1','ligue 1 (fl1)'],
    '🇫🇷 Ligue 2':['ligue 2'],
    '🇫🇷 Coupe de France':['coupe de france'],
    '🇵🇹 Primeira Liga':['primeira liga','liga portugal'],
    '🇵🇹 Liga Portugal 2':['liga portugal 2','segunda liga portugal'],
    '🇳🇱 Eredivisie':['eredivisie'],
    '🇳🇱 Eerste Divisie':['eerste divisie'],
    '🇧🇪 Belgian Pro League':['belgian pro league','jupiler pro league'],
    '🇹🇷 Süper Lig':['super lig','süper lig'],
    '🇬🇷 Greek Super League':['super league greece','greek super league'],
    '🇨🇭 Swiss Super League':['swiss super league'],
    '🇦🇹 Austrian Bundesliga':['austrian bundesliga'],
    '🇩🇰 Danish Superliga':['danish superliga'],
    '🇳🇴 Eliteserien':['eliteserien'],
    '🇸🇪 Allsvenskan':['allsvenskan'],
    '🇵🇱 Ekstraklasa':['ekstraklasa'],
    '🇨🇿 Czech First League':['czech first league','czech liga'],
    '🇧🇷 Brasileirão Série A':['brasileiro serie a','brasileirão','brazil serie a','serie a brazil'],
    '🇧🇷 Brasileirão Série B':['brasileiro serie b','brazil serie b'],
    '🇧🇷 Copa do Brasil':['copa do brasil'],
    '🇦🇷 Argentine Primera División':['argentine primera','liga profesional argentina','primera division argentina'],
    '🇦🇷 Copa Argentina':['copa argentina'],
    '🌎 Copa Libertadores':['copa libertadores','libertadores'],
    '🌎 Copa Sudamericana':['copa sudamericana','sudamericana'],
    '🇺🇸 Major League Soccer':['major league soccer','mls'],
    '🇺🇸 US Open Cup':['us open cup'],
    '🇲🇽 Liga MX':['liga mx'],
    '🇲🇽 Liga de Expansión MX':['liga de expansion','liga de expansión'],
    '🇨🇴 Categoría Primera A':['primera a colombia','categoria primera a'],
    '🇨🇱 Chilean Primera División':['primera division chile','chilean primera'],
    '🇺🇾 Uruguayan Primera División':['primera division uruguay','uruguayan primera'],
    '🇸🇦 Saudi Pro League':['saudi pro league','pro league saudi','saudi professional league'],
    '🇦🇪 UAE Pro League':['uae pro league','arabian gulf league'],
    '🇶🇦 Qatar Stars League':['qatar stars league'],
    '🇯🇵 J1 League':['j1 league','j league'],
    '🇯🇵 J2 League':['j2 league'],
    '🇰🇷 K League 1':['k league 1','k-league 1'],
    '🇨🇳 Chinese Super League':['chinese super league'],
    '🇮🇳 Indian Super League':['indian super league'],
    '🇦🇺 A-League Men':['a-league men','a league men','a-league'],
    '🇦🇺 A-League Women':['a-league women','a league women'],
    '🌍 CAF Champions League':['caf champions league'],
    '🌏 AFC Champions League Elite':['afc champions league','afc champions league elite'],
    '🌎 CONCACAF Champions Cup':['concacaf champions cup','concacaf champions league'],
}

def _league_group(name):
    lower=str(name).casefold()
    # Prefer longer, specific names: 'Club World Cup' before 'World Cup',
    # '2. Bundesliga' before 'Bundesliga', and women's before men's.
    matches=[(len(alias),title) for title,aliases in major_leagues.items()
             for alias in aliases if alias in lower]
    if matches:
        return max(matches,key=lambda x:x[0])[1]
    return None
league_groups={title:[] for title in major_leagues}
other_groups={}
for item in discoverable:
    event=item['event']
    label=_league_group(event.get('league',''))
    if label:
        league_groups[label].append(item)
    else:
        other_label=f"{event.get('league','Unknown league')} ({event.get('country','World')})"
        other_groups.setdefault(other_label,[]).append(item)
# Add the separately monitored football-data.org fixtures to the explorer.
# They may be available even when worldwide date-first discovery has no games.
for r in rows:
    fixture=r['fixture']
    label=_league_group(r.get('league',''))
    if not label:
        continue
    try:
        kickoff_dt=datetime.fromisoformat(r['kickoff'].replace('Z','+00:00'))
        home=fixture['homeTeam'].get('name','Home')
        away=fixture['awayTeam'].get('name','Away')
        if any(normalized_team(x['event'].get('home'))==normalized_team(home)
               and normalized_team(x['event'].get('away'))==normalized_team(away)
               and abs((x['event']['kickoff']-kickoff_dt).total_seconds())<7200
               for x in league_groups[label]):
            continue
        event={'home':home,'away':away,'league':label,'country':'',
               'local':kickoff_dt.astimezone(SYDNEY),'kickoff':kickoff_dt,
               'source':'football-data.org','id':fixture.get('id')}
        league_groups[label].append({'name':f"{home} vs {away} · {event['local']:%d %b %I:%M %p} Sydney · {label}",
                                      'model':r,'event':event})
    except (KeyError,TypeError,ValueError,AttributeError):
        continue
league_groups.update(other_groups)
st.markdown('**🏆 Step 1 · Choose a league**')
st.caption('Broad competition directory inspired by bet365 football categories (not affiliated or synchronised). Fixtures and teams appear only where your connected football data providers return them.')
league_names=['All leagues']+list(major_leagues)+sorted(other_groups)
selected_league=st.selectbox('League / competition',league_names,key='worldwide_league_filter')
league_items=(discoverable if selected_league=='All leagues' else league_groups[selected_league])
if selected_league=='All leagues':
    league_items=list(discoverable)+[item for title in major_leagues for item in league_groups[title]
                                  if item['event'].get('source')=='football-data.org']
league_teams=sorted({str(team) for item in league_items
                     for team in (item['event'].get('home'),item['event'].get('away')) if team})
st.caption(f'{len(league_items)} upcoming fixtures · {len(league_teams)} teams in the available fixture feed')
st.markdown('**⚽ Step 2 · View teams and matches**')
team_filter=st.selectbox('Team',['All teams']+league_teams,key='worldwide_team_filter')
visible_worldwide=[item for item in league_items
                   if team_filter=='All teams' or team_filter in (item['event'].get('home'),item['event'].get('away'))]
if visible_worldwide:
    team_rows=[]
    for item in visible_worldwide:
        ev=item['event']
        team_rows.append({'Home team':ev.get('home',''), 'Away team':ev.get('away',''),
                          'Kickoff (Sydney)':ev['local'].strftime('%d %b, %I:%M %p'),
                          'League':ev.get('league',''),'Country':ev.get('country',''),
                          'Research status': 'Model ready' if item.get('model') and item['model'].get('result') else 'Select to research'})
    st.dataframe(pd.DataFrame(team_rows),hide_index=True,use_container_width=True)
    st.caption('Select a fixture below and tap Research. Historical results are checked against available authorised sources; unavailable records are never invented.')
else:
    st.info('No upcoming fixtures found for this league and team in the current date range. Try another league or date.')
picked_ids=set(st.session_state.get('worldwide_picked_ids', []))
preselected=[item['name'] for item in visible_worldwide
             if str(item['event']['source'])+':'+str(item['event']['id']) in picked_ids]
st.markdown('**🎯 Step 3 · Select fixtures to analyse**')
# Reset only the fixture multiselect when league/team changes, avoiding invalid stale options.
selector_scope=(selected_league,team_filter)
if st.session_state.get('worldwide_selector_scope')!=selector_scope:
    st.session_state['worldwide_selector_scope']=selector_scope
    st.session_state['worldwide_fixture_selection']=preselected
visible_options=[item['name'] for item in visible_worldwide]
st.session_state['worldwide_fixture_selection']=[name for name in st.session_state.get('worldwide_fixture_selection',[])
                                                  if name in visible_options]
selected_worldwide=st.multiselect('Matches in selected league',visible_options,
                                   key='worldwide_fixture_selection',
                                   help='Choose fixtures from this league to research with API-Football Pro when supported.')
# Model selected API-Football worldwide fixtures on demand to conserve quota.
if 'worldwide_models' not in st.session_state:
    st.session_state['worldwide_models']={}
if selected_worldwide:
    st.caption('⚡ Automatic Pro analysis: selecting a match starts verified history research. Cached results avoid repeating requests.')
    if secondary_key:
        for name in selected_worldwide[:8]:
            if name not in st.session_state['worldwide_models']:
                item=worldwide_options[name]
                if item.get('model') and item['model'].get('result'):
                    continue
                with st.spinner('Pro analysing '+name+'…'):
                    row,error=_cached_pro_worldwide(secondary_key,item['event'],_forecast_variant)
                st.session_state['worldwide_models'][name]={'row':row,'error':error}
    else:
        st.warning('API_FOOTBALL_KEY is missing; Pro history cannot run.')
    if st.button('🔎 Run Pro analysis for selected matches',type='primary',help='Fetch completed team matches and H2H. Uses API requests.'):
        st.session_state['worldwide_models']={k:v for k,v in st.session_state['worldwide_models'].items() if k not in selected_worldwide}
        for name in selected_worldwide[:8]:
            item=worldwide_options[name]
            if item['model'] and item['model'].get('result'):
                continue
            row,error=_cached_pro_worldwide(secondary_key,item['event'],_forecast_variant)
            st.session_state['worldwide_models'][name]={'row':row,'error':error}
    for name in selected_worldwide:
        cached=st.session_state['worldwide_models'].get(name)
        if cached and 'Last parameter' in str(cached.get('error','')):
            st.session_state['worldwide_models'].pop(name,None)
            cached=None
        if cached:
            if cached.get('error'):
                st.error(f"Research unavailable for {name}: {cached['error']}")
            if cached['row']:
                worldwide_options[name]['model']=cached['row']
                histories[name]=cached['row']['past']
                st.success(f"Prediction ready: {name}")
                _top=cached['row']['result'].get('scores',[])
                if _top:
                    st.markdown('### 🎯 Pro predicted exact scores')
                    st.dataframe(pd.DataFrame([{'Score':f'{h}–{a}','Model probability':f'{p:.1%}'}
                                               for h,a,p in _top[:5]]),hide_index=True,use_container_width=True)
                    st.caption('Estimated score probabilities, not guaranteed outcomes.')
                st.caption('Verified research source: '+', '.join(cached['row'].get('research_sources',['Football match data provider'])))
                details=cached['row'].get('history_counts',{})
                if details:
                    st.caption(f"Pro research coverage: {details.get('home',0)} completed home-team games, {details.get('away',0)} completed away-team games. H2H and venue splits are displayed below when available.")
                with st.expander('🔍 Research requests and provenance'):
                    for detail in cached['row'].get('research_details',[]):
                        st.write('• '+detail)
                    st.caption('Only verified completed matches enter the mathematical model; Pro access does not guarantee a correct score.')
                _ctx=cached['row'].get('research_context',{})
                with st.expander('🧠 Deep Pro research · player availability, tactics, standings',expanded=True):
                    st.caption('Verified API-Football data only. Missing data is unknown, not a clean bill of health. External internet-wide research requires a separately configured licensed news/search source.')
                    for _side in ('home','away'):
                        _season=_ctx.get(_side+'_season')
                        if _season:
                            st.markdown('**'+_side.title()+' team · season form and tactics**')
                            st.write('Recent league form:',_season.get('form') or 'Not provided')
                            st.write('Season goals:',_season.get('goals') or 'Not provided')
                            st.write('Common formations:',_season.get('lineups') or 'Not provided')
                            st.write('Clean sheets:',_season.get('clean_sheet') or 'Not provided')
                    if _ctx.get('standings'):
                        st.markdown('**League standings**')
                        st.dataframe(pd.DataFrame(_ctx['standings']),hide_index=True,use_container_width=True)
                    if _ctx.get('injuries'):
                        st.markdown('**Reported player injuries / availability concerns**')
                        st.dataframe(pd.DataFrame(_ctx['injuries']),hide_index=True,use_container_width=True)
                    else:
                        st.caption('No injury records returned. This does not prove that all players are fit.')
                    if _ctx.get('confirmed_lineups'):
                        st.markdown('**Provider-reported lineups and formations**')
                        st.dataframe(pd.DataFrame(_ctx['confirmed_lineups']),hide_index=True,use_container_width=True)
                    else:
                        st.caption('Confirmed formations are not available yet.')
                    st.caption(_ctx.get('limitations','Contextual factors are not automatically calibrated as score multipliers.'))
                    for _warn in cached['row'].get('research_warnings',[])[:5]:
                        st.caption('Data limitation: '+str(_warn))
                research=cached['row']['result']
                with st.expander('📊 Full mathematical research · '+name,expanded=True):
                    st.markdown('**Home win / Draw / Away win — probability model**')
                    st.bar_chart(pd.DataFrame({'Probability (%)':[round(research['home_win']*100,2),round(research['draw']*100,2),round(research['away_win']*100,2)]},index=['Home win','Draw','Away win']))
                    st.markdown('**Expected goals (Poisson goal model)**')
                    st.bar_chart(pd.DataFrame({'Expected goals':[research['home_xg'],research['away_xg']]},index=['Home','Away']))
                    st.markdown('**Recent form: overall and venue-specific**')
                    stats_rows=[]
                    for title,key in [('Home · overall','home_stats'),('Home · home only','home_venue_stats'),('Away · overall','away_stats'),('Away · away only','away_venue_stats')]:
                        x=research.get(key)
                        if x:stats_rows.append({'Team / split':title,'Matches':x['played'],'Wins':x['wins'],'Draws':x['draws'],'Losses':x['losses'],'Goals scored / game':round(x['scored'],2),'Goals conceded / game':round(x['conceded'],2)})
                    if stats_rows:st.dataframe(pd.DataFrame(stats_rows),hide_index=True,use_container_width=True)
                    for title,key in [('Home · last 10 overall','home_last10'),('Home · last 10 at home','home_home10'),('Away · last 10 overall','away_last10'),('Away · last 10 away','away_away10')]:
                        games=research.get(key,[])
                        st.markdown('**'+title+' ('+str(len(games))+'/10 available)**')
                        if games:
                            st.line_chart(pd.DataFrame([{'Match':str(i+1),'Scored':g['gf'],'Conceded':g['ga']} for i,g in enumerate(reversed(games))]).set_index('Match'))
                        else:st.caption('No verified matches available for this split.')
                    h2h=research.get('h2h_last10',[])
                    st.markdown('**Head-to-head — '+str(len(h2h))+'/10 available**')
                    if h2h:st.dataframe(pd.DataFrame(h2h),hide_index=True,use_container_width=True)
                    else:st.caption('No verified previous meetings available.')
                    st.markdown('**Top exact-score probabilities**')
                    st.bar_chart(pd.DataFrame({'Probability (%)':[round(p*100,2) for h,a,p in research['scores']]},index=[f'{h}-{a}' for h,a,p in research['scores']]))
                    if min(len(research.get('home_last10',[])),len(research.get('away_last10',[])),len(research.get('home_home10',[])),len(research.get('away_away10',[])))<10:
                        st.warning('Fewer than 10 verified results exist in at least one split. This is a limited-sample estimate, not a fully researched 10-match comparison.')
                    st.caption('Mathematical conclusion: most likely result = '+max([('Home win',research['home_win']),('Draw',research['draw']),('Away win',research['away_win'])],key=lambda x:x[1])[0]+'. This is the highest model probability, not a guaranteed outcome.')
            elif cached['error']:
                st.warning(f"Verified statistical model not ready: {name}. {cached['error']}")
                from urllib.parse import quote_plus
                ev=worldwide_options[name]['event']
                query=quote_plus(f"{ev.get('home','')} {ev.get('away','')} football last 10 results head to head")
                st.markdown(f"[🔎 Research match history across public websites](https://www.google.com/search?q={query})")
                st.caption("External search results are references only, not automatically verified or used in the probability model.")
for name in selected_worldwide:
    candidate=worldwide_options[name]['model']
    if candidate and candidate.get('result') and not any(str(r['fixture'].get('provider'))+':'+str(r['fixture'].get('id'))==str(candidate['fixture'].get('provider'))+':'+str(candidate['fixture'].get('id')) for r in rows):
        rows.append(candidate)
rows.sort(key=lambda r:r['kickoff'])
unmodelled=[worldwide_options[name] for name in selected_worldwide if not worldwide_options[name]['model'] or not worldwide_options[name]['model'].get('result')]
if unmodelled:
    st.info(f"{len(unmodelled)} selected worldwide match(es) do not have sufficient compatible historical data for exact-score predictions. They are displayed for discovery only.")
st.subheader('🎯 Match Analysis Studio')
chosen_labels=st.multiselect('Select fixtures to analyse and combine',list(labels),default=list(labels)[:min(8,len(labels))],help='Select at least two fixtures for exact-score doubles. The available fixtures depend on your API plan and chosen competitions.')
chosen_rows=[labels[k] for k in chosen_labels]
for name in selected_worldwide:
    candidate=worldwide_options[name]['model']
    if candidate and candidate.get('result') and candidate not in chosen_rows:
        chosen_rows.append(candidate)
if selected_worldwide and not any(worldwide_options[name]['model'] and worldwide_options[name]['model'].get('result') for name in selected_worldwide):
    st.caption('To calculate doubles, choose two fixtures with verified model data from the detailed-analysis selector.')

for e in errors:st.warning(e)
with st.expander('Why are some matches missing? · API coverage diagnostics'):
    st.caption('API-Football backup is used when primary fixture/history data is missing. Both providers have free-plan limits. Backup snapshots may be outdated.')
    if fixture_counts:st.dataframe(pd.DataFrame(fixture_counts),hide_index=True,use_container_width=True)
    st.caption('All kickoffs are shown in Sydney local time (AEDT/AEST). Matches without sufficient history appear without predictions. Provider team IDs are never mixed in score modelling.')
conn=None
_ledger_status={};_ledger_report={}
try:
    _database_url=st.secrets.get('DATABASE_URL','')
except Exception:
    _database_url=''
_database_url=_database_url or os.environ.get('DATABASE_URL','')
try:
    conn=connect()
    from live_ledger import maintain_archive
    _ledger_status,_ledger_report=maintain_archive(conn,rows,histories,database_url=_database_url)
except Exception:
    _ledger_status={'state':'partial','central_configured':bool(_database_url),'durable':False}
    st.warning('Archive synchronization could not finish. Original local forecasts are preserved.')

# Queue the complete old server archive once per model/source set. Keys remain in memory.
from revision_jobs import start_or_resume_revision_job, get_revision_status
_revision_status=get_revision_status()
def _retry_archive_revisions():
    return start_or_resume_revision_job(
        api_key=secondary_key,
        primary_get=_primary_evidence_get if key else None,
        archive_rows=load(conn) if conn is not None else [],force=True)
try:
    if conn is not None and (key or secondary_key):
        _revision_status=start_or_resume_revision_job(
            api_key=secondary_key,
            primary_get=_primary_evidence_get if key else None,
            archive_rows=load(conn))
except Exception:
    _revision_status={'state':'error'}

# Corner assistant: works with live loaded fixtures and modelled results.
# Optional OPENAI_API_KEY enables conversational responses; the local fallback
# remains functional without any additional paid service.
def _assistant_reply(question):
    """Evidence-grounded on-site research assistant; no invented results."""
    import re
    q=question.casefold().strip()
    now_utc=datetime.now(timezone.utc)
    today_local=datetime.now(SYDNEY).date()
    future=sorted(
        [r for r in rows if r.get('result') and
         datetime.fromisoformat(r['kickoff'].replace('Z','+00:00'))>=now_utc],
        key=lambda r:r['kickoff'])
    def name(r):
        f=r['fixture']
        return f"{f['homeTeam'].get('name','Home')} vs {f['awayTeam'].get('name','Away')}"
    def local(r):
        return datetime.fromisoformat(r['kickoff'].replace('Z','+00:00')).astimezone(SYDNEY)
    def evidence(r):
        p=r['result']
        past=r.get('past') or []
        home_id=r['fixture']['homeTeam'].get('id')
        away_id=r['fixture']['awayTeam'].get('id')
        def team_games(tid,venue=None):
            games=[g for g in past if g.get('status')=='FINISHED' and
                   (g.get('homeTeam',{}).get('id')==tid or g.get('awayTeam',{}).get('id')==tid)]
            if venue=='home':games=[g for g in games if g['homeTeam'].get('id')==tid]
            if venue=='away':games=[g for g in games if g['awayTeam'].get('id')==tid]
            return sorted(games,key=lambda g:g.get('utcDate',''),reverse=True)[:10]
        def summary(games,tid):
            w=d=l=gf=ga=0
            for g in games:
                sc=g.get('score',{}).get('fullTime',{})
                if not isinstance(sc.get('home'),int) or not isinstance(sc.get('away'),int):continue
                is_home=g['homeTeam'].get('id')==tid
                x,y=(sc['home'],sc['away']) if is_home else (sc['away'],sc['home'])
                gf+=x;ga+=y
                if x>y:w+=1
                elif x==y:d+=1
                else:l+=1
            return f"{len(games)} games · W{w} D{d} L{l} · GF {gf} GA {ga}"
        h_all=team_games(home_id);a_all=team_games(away_id)
        h_venue=team_games(home_id,'home');a_venue=team_games(away_id,'away')
        h2h=[g for g in past if
             {g.get('homeTeam',{}).get('id'),g.get('awayTeam',{}).get('id')}=={home_id,away_id}
             and g.get('status')=='FINISHED']
        h2h=sorted(h2h,key=lambda g:g.get('utcDate',''),reverse=True)[:10]
        scores=p.get('scores',[])[:5]
        top=', '.join(f"{h}-{a} ({prob:.1%})" for h,a,prob in scores) or 'unavailable'
        sources=', '.join(r.get('research_sources') or ['connected verified football data'])
        text=(f"**{name(r)}** · {local(r):%d %b %Y, %I:%M %p} Sydney · {r.get('league','')}\n\n"
              f"**Last 10 available:**\n\n"
              f"- Home team, overall: {summary(h_all,home_id)}\n"
              f"- Home team, home fixtures: {summary(h_venue,home_id)}\n"
              f"- Away team, overall: {summary(a_all,away_id)}\n"
              f"- Away team, away fixtures: {summary(a_venue,away_id)}\n"
              f"- Verified H2H: {len(h2h)} previous meetings in accessible history\n\n"
              f"**Model (1X2):** Home {p['home_win']:.1%} · Draw {p['draw']:.1%} · Away {p['away_win']:.1%}\n\n"
              f"**Expected goals:** Home {p['home_xg']:.2f}, Away {p['away_xg']:.2f}\n\n"
              f"**Five most likely exact scores:** {top}\n\n"
              f"**Source:** {sources}.")
        if len(h_all)<10 or len(a_all)<10 or len(h_venue)<10 or len(a_venue)<10:
            text+='\n\n⚠️ At least one form split has fewer than 10 verified matches. Treat this as limited-sample analysis.'
        return text
    # Respond to requests about the website itself.
    if any(x in q for x in ['how to','how do','website','navigation','where is','settings','accuracy','help']):
        return ('**ZicZac website guide:** Home shows match previews. Predict shows detailed '
                'statistical forecasts. Doubles lets you filter by league and team and choose two '
                'matches. Worldwide Match Finder lists discovery-only fixtures. Archive tracks '
                'saved predictions. I use loaded data, not unrestricted live internet browsing.')
    # A request for five exact-score doubles is different from five exact-score
    # outcomes for a single game, and different from double-chance picks.
    if any(x in q for x in ['double','accumulator','acca','parlay']):
        if len(future)<2:
            return ('I need at least two upcoming fixtures with verified model history to calculate '
                    'exact-score doubles. Expand monitored competitions and date range, or select '
                    'two matches under **Doubles**. I cannot responsibly invent missing data.')
        from itertools import combinations as _combinations
        candidates=[]
        for first,second in _combinations(future[:30],2):
            if not first['result'].get('scores') or not second['result'].get('scores'):continue
            h1,a1,p1=first['result']['scores'][0]
            h2,a2,p2=second['result']['scores'][0]
            candidates.append((p1*p2,first,second,(h1,a1,p1),(h2,a2,p2)))
        candidates.sort(key=lambda x:x[0],reverse=True)
        if not candidates:return 'Not enough verified exact-score model outputs for two-leg doubles.'
        lines=['**Top five two-match exact-score doubles (model-ranked, not guaranteed):**']
        for i,(joint,first,second,sc1,sc2) in enumerate(candidates[:5],1):
            lines.append(f"{i}. **{name(first)} {sc1[0]}-{sc1[1]}** ({sc1[2]:.1%}) + "
                         f"**{name(second)} {sc2[0]}-{sc2[1]}** ({sc2[2]:.1%}) "
                         f"· combined estimate **{joint:.2%}**")
        lines.append('**Research basis:** Verified historical scores and the website’s goal model. '
                     'Combined estimates multiply two model probabilities and assume independence. '
                     'The five suggestions may reuse fixtures; they are not independent bets. '
                     'No score is certain, and the model does not verify injuries or confirmed lineups.')
        lines.append('For your own teams and leagues, open **Doubles → Choose your league and teams**.')
        return '\n\n'.join(lines)
    if any(w in q for w in ['today','tomorrow','upcoming','fixture','schedule','next match']):
        day=today_local+timedelta(days=1) if 'tomorrow' in q else today_local if 'today' in q else None
        ready=[r for r in future if day is None or local(r).date()==day]
        if ready:
            return '**Upcoming prediction-ready games (Sydney time):**\n\n'+'\n\n'.join(
                f"- **{name(r)}** · {local(r):%d %b, %I:%M %p} · {r.get('league','')} · "
                f"top score {r['result']['scores'][0][0]}-{r['result']['scores'][0][1]} "
                f"({r['result']['scores'][0][2]:.1%})"
                for r in ready[:12])
        discovered=[x['event'] for x in discoverable if
                    x['event'].get('kickoff') and x['event']['kickoff']>=now_utc and
                    (day is None or x['event']['local'].date()==day)]
        if discovered:
            return ('**Upcoming discovered fixtures (Sydney time; no verified score forecast):**\n\n'
                    +'\n\n'.join(f"- {e['home']} vs {e['away']} · {e['local']:%d %b, %I:%M %p} · {e.get('league','')}"
                                     for e in discovered[:12])
                    +'\n\nThese fixtures are not automatically prediction-ready.')
        return 'No upcoming fixtures are currently loaded for that date. Try a wider fixture date range.'
    ignored={'score','scores','match','predict','prediction','about','details','analysis',
             'league','team','football','correct','research','deep','last','five','give','show'}
    tokens=[x for x in re.findall(r'[a-z]{4,}',q) if x not in ignored]
    matches=[r for r in future if any(token in (name(r)+' '+str(r.get('league',''))).casefold() for token in tokens)]
    if matches:
        return evidence(matches[0])+'\n\n**Conclusion:** These are statistical estimates, not a mathematically proven result or a guaranteed bet.'
    return ('Ask for **“Tomorrow’s matches”**, **“Five exact-score doubles”**, or '
            '**“Chelsea deep analysis”**. I can report verified last-ten form, venue splits, '
            'H2H, expected goals and score probabilities when those records are loaded. '
            'I cannot claim to have searched every website or guarantee a winning bet.')

with st.container(key='ziczac_assistant_corner'):
    with st.popover('🤖 Ask ZicZac AI',use_container_width=False):
        st.markdown('**⚽ ZicZac Football Assistant**')
        st.caption('Ask about upcoming games, teams, exact scores or five doubles. Answers use the website’s currently loaded match data.')
        if 'zz_chat_messages' not in st.session_state:
            st.session_state.zz_chat_messages=[]
        for msg in st.session_state.zz_chat_messages[-10:]:
            with st.chat_message(msg['role']):
                st.markdown(msg['content'])
        question=st.chat_input('Ask about a match or five doubles…',key='zz_corner_chat')
        if question:
            st.session_state.zz_chat_messages.append({'role':'user','content':question})
            answer=_assistant_reply(question)
            st.session_state.zz_chat_messages.append({'role':'assistant','content':answer})
            with st.chat_message('user'):st.markdown(question)
            with st.chat_message('assistant'):st.markdown(answer)
        if st.button('Clear chat',key='zz_chat_clear'):
            st.session_state.zz_chat_messages=[]
            st.rerun()
st.markdown("""<style>
.st-key-ziczac_assistant_corner {
    position:fixed!important;bottom:88px;right:14px;z-index:999!important;
    width:auto!important;max-width:calc(100vw - 28px);
}
.st-key-ziczac_assistant_corner [data-testid="stPopover"] > button {
    border-radius:999px!important;background:linear-gradient(125deg,#6845e8,#963ee4)!important;
    border:2px solid #b39aff!important;color:white!important;
    box-shadow:0 8px 26px #0009!important;font-weight:800!important;
    padding:11px 16px!important;min-height:49px!important;
}
@media(max-width:600px){.st-key-ziczac_assistant_corner{right:12px;bottom:90px}}

/* Bright, accessible chat composer and larger expanded panel on iPhone. */
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) {
    width:min(540px,calc(100vw - 22px))!important;
    max-width:calc(100vw - 22px)!important;
    background:linear-gradient(160deg,#1b315d,#122044)!important;
    border:2px solid #8d75ff!important;
    border-radius:20px!important;
    box-shadow:0 16px 48px #000b,0 0 0 3px #a28aff25!important;
    padding:18px!important;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] {
    border:2px solid #9c82ff!important;
    border-radius:17px!important;
    background:#233a6d!important;
    min-height:76px!important;
    box-shadow:0 0 0 3px #9275ff28,0 8px 20px #0004!important;
    transition:border-color .15s,box-shadow .15s,background .15s;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"]:focus-within {
    border:3px solid #e2b7ff!important;
    background:#2c437d!important;
    box-shadow:0 0 0 5px #ac83ff50,0 0 25px #9671ff70!important;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] textarea {
    min-height:54px!important;
    font-size:17px!important;
    line-height:1.5!important;
    color:#fff!important;
    caret-color:#fff!important;
    padding:15px 12px!important;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] textarea::placeholder {
    color:#d3dcff!important;
    opacity:1!important;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] button {
    background:#7655e9!important;
    border-radius:12px!important;
    min-width:44px!important;
    min-height:44px!important;
}
[data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatMessage"] {
    background:#1b3159!important;
    border:1px solid #4d69a2!important;
    border-radius:14px!important;
    margin-bottom:8px;
}
@media(max-width:600px){
  [data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) {
    width:calc(100vw - 18px)!important;
    max-width:calc(100vw - 18px)!important;
    max-height:65dvh!important;
    overflow-y:auto!important;
    padding:14px!important;
  }
  [data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] {
    min-height:84px!important;
  }
  [data-testid="stPopoverBody"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] textarea {
    font-size:18px!important;
    min-height:60px!important;
  }
}

</style>""",unsafe_allow_html=True)

with active_page_slot:
    if view=='deep':
        # Supply the ten-AI panel with the same current, already-discovered
        # fixture rows as the statistical Deep Research screen. Keep render(st)
        # backward-compatible with existing Streamlit cached modules.
        st.session_state["ziczac_ten_ai_context"] = {
            "rows": eligible, "histories": histories}
        from llm_research_ui import render as render_five_ai
        render_five_ai(st)
        st.divider()
    if view=='finished':
        # One truthful, identity-verified scoreboard across scheduled and
        # privately saved website, Deep Research and individual AI forecasts.
        from ziczac_unified_audit_ui import render as render_unified_tracker
        render_unified_tracker(st, database_url=_database_url)
        st.divider()
        from v10_status_ui import render as render_v10_status
        render_v10_status(st)
        st.divider()
        from v17_confidence_ui import render as render_v17_confidence
        render_v17_confidence(st)
        st.divider()
        from revision_ui import render_revision_panel
        render_revision_panel(st, _revision_status, sydney_kickoff, _retry_archive_revisions)
        st.divider()
        st.subheader('🏁 Finished matches · Prediction results')
        st.caption('🟢 HIT = the predicted exact score matches the verified full-time score. 🔴 ✕ = a different final score. Only forecasts saved before kickoff are evaluated.')
        if conn is None:
            st.error('Prediction archive storage is unavailable.')
        else:
            from api_football import _request as _finished_api_request
            from result_verification import fetch_saved_result, verification_batch
            archived=load(conn)
            now_utc=datetime.now(timezone.utc)
            due=[]
            for saved in archived:
                try:
                    kickoff_dt=datetime.fromisoformat(saved['kickoff'].replace('Z','+00:00'))
                    saved_dt=datetime.fromisoformat(saved['saved_at'].replace('Z','+00:00'))
                except (ValueError,TypeError,AttributeError):
                    continue
                if saved_dt < kickoff_dt and kickoff_dt < now_utc and saved['actual_score'] is None:
                    due.append(saved)
            # Check most recently completed fixtures first, not the oldest 40 pending rows.
            due.sort(key=lambda item: item.get('kickoff') or '', reverse=True)
            # The local live-archive and immutable GitHub shadow archive are
            # different datasets. Show that distinction before checking scores.
            from finished_result_explainer import research_archive_summary
            _shadow_summary=research_archive_summary()
            if _shadow_summary.get('frozen'):
                st.caption(
                    f"GitHub research archive: {_shadow_summary['frozen']} original "
                    f"pre-match v8 forecasts; {_shadow_summary['verified']} verified "
                    f"final scores; {_shadow_summary['doubles_pending']} five-double "
                    "sets still awaiting both results. This archive is separate "
                    "from the local Finished forecasts counter."
                )
            st.caption(f"Local website archive: {len(archived)} saved forecasts; "
                       f"{len(due)} past-kickoff forecasts awaiting a verified "
                       "regulation-time final score. The Check button inspects "
                       "up to 10 eligible local records per press.")
            if st.button('🔄 Check completed results',key='finished_refresh',type='primary'):
                verified=[]
                errors=[]
                _batch,_next_cursor=verification_batch(due,st.session_state.get('finished_verification_cursor',0))
                st.session_state['finished_verification_cursor']=_next_cursor
                for saved in _batch:
                    try:
                        match,lookup_errors=fetch_saved_result(
                            saved,
                            primary_get=(lambda path: get_json(path,key)) if key else None,
                            secondary_get=(lambda path,params: _finished_api_request(secondary_key,path,params)) if secondary_key else None)
                        errors.extend(lookup_errors)
                        if match and match.get('status')=='FINISHED':
                            verified.append(match)
                    except Exception as exc:
                        errors.append(str(exc)[:140])
                updated=reconcile(conn,verified)
                if updated:
                    st.success(f'Verified {updated} new finished forecast(s), '
                               'matching provider, teams, kickoff and regulation-time score.')
                elif not _batch:
                    st.info('No local past-kickoff forecasts are ready for '
                            'result verification yet. Future matches and the '
                            'separate GitHub research archive do not count as '
                            'completed local forecasts.')
                else:
                    st.info(f'Checked {len(_batch)} eligible local forecast(s); '
                            'none received a matching verified full-time result '
                            'yet. This is not an exact-score loss.')
                if errors:
                    st.warning('Some results could not be verified: '+errors[0])
                archived=load(conn)
            completed=[]
            pending=0
            for saved in archived:
                try:
                    kickoff_dt=datetime.fromisoformat(saved['kickoff'].replace('Z','+00:00'))
                    saved_dt=datetime.fromisoformat(saved['saved_at'].replace('Z','+00:00'))
                except (ValueError,TypeError,AttributeError):
                    continue
                if saved_dt>=kickoff_dt:
                    continue
                actual=saved.get('actual_score')
                if not actual or saved.get('verification_status')!='verified':
                    pending+=1
                    continue
                predicted=str(saved.get('predicted_score') or '')
                hit=predicted==str(actual)
                completed.append({'Status':'🟢 HIT' if hit else '🔴 ✕',
                                  'Home team':str(saved.get('home') or 'Unknown home team'),
                                  'Away team':str(saved.get('away') or 'Unknown away team'),
                                  'Match':str(saved.get('home') or 'Unknown home team')+' vs '+str(saved.get('away') or 'Unknown away team'),
                                  'Predicted score':predicted,'Actual score':str(actual),
                                  'League':saved.get('league',''),
                                  'Kickoff (Sydney)':sydney_kickoff(saved.get('kickoff','')),
                                  '_kickoff_sort':saved.get('kickoff','')})
            # Permanent GitHub-backed pre-match evidence survives Streamlit restarts.
            # Merge it with local SQLite results, deduplicating by fixture ID when possible.
            try:
                from persist_prematch import earliest_snapshots, load_json, verified_result, RESULTS as _verified_path
                _permanent_results=load_json(_verified_path,{})
                _originals=earliest_snapshots()
                _seen_ids={(item.get('provider'),str(item['fixture_id'])) for item in archived
                           if item.get('verification_status')=='verified' and item.get('actual_score') and item.get('fixture_id') is not None}
                for _fid,_original in _originals.items():
                    if ('API-Football',str(_fid)) in _seen_ids:
                        continue
                    _final=_permanent_results.get(str(_fid))
                    if not verified_result(_original,_final,str(_fid)):
                        continue
                    _pred=_original.get('predicted_score')
                    if not isinstance(_pred,list) or len(_pred)!=2:
                        continue
                    _pred_text='-'.join(map(str,_pred))
                    _actual_text=f"{_final['home_goals']}-{_final['away_goals']}"
                    _home=str(_original.get('home_team') or 'Unknown home team')
                    _away=str(_original.get('away_team') or 'Unknown away team')
                    completed.append({'Status':'🟢 HIT' if _pred_text==_actual_text else '🔴 ✕',
                        'Home team':_home,'Away team':_away,
                        'Match':_home+' vs '+_away,'Predicted score':_pred_text,
                        'Actual score':_actual_text,'League':_original.get('competition',''),
                        'Kickoff (Sydney)':sydney_kickoff(_original.get('kickoff_utc','')),
                        '_kickoff_sort':_original.get('kickoff_utc','')})
            except (OSError,ValueError,TypeError,KeyError) as _archive_error:
                st.caption('Permanent prediction archive temporarily unavailable: '+str(_archive_error)[:120])
            # Show the newest completed matches at the top.
            completed.sort(key=lambda item: item.get('_kickoff_sort') or '', reverse=True)
            hits=sum(x['Status']=='🟢 HIT' for x in completed)
            # Score-distribution diagnostics: the expected number of top-score
            # hits is the sum of probabilities saved before each match.
            # A single observed hit rate must not be mistaken for proof that
            # the model is worse than its stated 8–12% exact-score chances.
            _expected_hits=0.0
            _expected_count=0
            _observed_subset_hits=0
            _top3_hits=0
            _top3_count=0
            _score_log_losses=[]
            _league_quality={}
            for _saved in archived:
                if _saved.get('verification_status')!='verified' or not _saved.get('actual_score') or not _saved.get('scores_json'):
                    continue
                try:
                    _kick=datetime.fromisoformat(_saved['kickoff'].replace('Z','+00:00'))
                    _saved_at=datetime.fromisoformat(_saved['saved_at'].replace('Z','+00:00'))
                    if _saved_at>=_kick:continue
                    _sc=json.loads(_saved['scores_json'])
                    if not isinstance(_sc,list) or not _sc:continue
                    _top=float(_sc[0][2])
                    if not 0<=_top<=1:continue
                    _expected_hits+=_top
                    _expected_count+=1
                    _observed_subset_hits+=int(str(_saved.get('predicted_score'))==str(_saved['actual_score']))
                    _league=str(_saved.get('league') or 'Unknown')
                    _league_quality.setdefault(_league,{'matches':0,'hits':0,'expected':0.0})
                    _league_quality[_league]['matches']+=1
                    _league_quality[_league]['hits']+=int(str(_saved.get('predicted_score'))==str(_saved['actual_score']))
                    _league_quality[_league]['expected']+=_top
                    _actual_pair=tuple(int(v) for v in str(_saved['actual_score']).split('-'))
                    _top3_count+=1
                    _top3_hits+=int(any((int(row[0]),int(row[1]))==_actual_pair for row in _sc[:3]))
                    # Only top scores were archived, so a full score-grid
                    # log loss cannot be reconstructed without inventing tails.
                except (ValueError,TypeError,IndexError,KeyError,AttributeError,json.JSONDecodeError):
                    continue
            # Evaluate the separately important match-outcome prediction.
            _outcome_count=0
            _outcome_hits=0
            _brier_values=[]
            for _saved in archived:
                _actual=_saved.get('actual_score')
                if not _actual or _saved.get('verification_status')!='verified':continue
                try:
                    _kick=datetime.fromisoformat(_saved['kickoff'].replace('Z','+00:00'))
                    _saved_at=datetime.fromisoformat(_saved['saved_at'].replace('Z','+00:00'))
                    if _saved_at>=_kick:continue
                    _gh,_ga=(int(x) for x in _actual.split('-'))
                    _p=[float(_saved['home_prob']),float(_saved['draw_prob']),float(_saved['away_prob'])]
                    if any(not (0<=v<=1) for v in _p):continue
                    _actual_outcome=0 if _gh>_ga else 1 if _gh==_ga else 2
                    _outcome_count+=1
                    _outcome_hits+=int(max(range(3),key=lambda i:_p[i])==_actual_outcome)
                    _brier_values.append(sum((v-int(i==_actual_outcome))**2 for i,v in enumerate(_p))/3)
                except (ValueError,TypeError,KeyError,AttributeError):
                    continue
            a,b,c=st.columns(3)
            a.metric('Finished forecasts',len(completed))
            b.metric('Exact-score hits',hits)
            c.metric('Hit rate',f'{hits/len(completed):.1%}' if completed else '—')
            if _expected_count:
                _d1,_d2,_d3=st.columns(3)
                _d1.metric('Expected exact-score hits',f'{_expected_hits:.1f}')
                _d2.metric('Top-3 score coverage',f'{_top3_hits}/{_top3_count}' if _top3_count else '—')
                _d3.metric('Expected top-score rate',f'{_expected_hits/_expected_count:.1%}')
                st.caption(f'Among {_expected_count} saved forecasts with probability data, the model expected about {_expected_hits:.1f} exact-score hits and observed {_observed_subset_hits}. These figures use the same local archive sample.')
                _league_rows=[{'Competition':name,'Completed':v['matches'],
                               'Exact hits':v['hits'],
                               'Expected hits':round(v['expected'],2),
                               'Observed hit rate':f"{v['hits']/v['matches']:.1%}"}
                              for name,v in _league_quality.items()]
                with st.expander('🔬 Accuracy audit by competition · actual vs expected'):
                    st.dataframe(pd.DataFrame(sorted(_league_rows,key=lambda x:-x['Completed'])),
                                 hide_index=True,use_container_width=True)
                    st.caption('A league with only a few completed predictions is not enough to establish which model performs better.')
            _oc1,_oc2=st.columns(2)
            _oc1.metric('Match outcome accuracy (1X2)',f'{_outcome_hits/_outcome_count:.1%}' if _outcome_count else '—')
            _oc2.metric('1X2 Brier score · lower better',f'{sum(_brier_values)/len(_brier_values):.3f}' if _brier_values else '—')
            st.caption('Exact-score hits, winner/draw accuracy and probability calibration measure different things. Predictions are evaluated as saved before kickoff.')
            st.caption(f'{pending} saved pre-match predictions await verified results. Each check processes up to 10 matches from their original providers.')
            _legacy_count=sum(item.get('verification_status')=='legacy_unverified' for item in archived)
            if _legacy_count:
                st.info(f'{_legacy_count} older forecasts need their match identity and regulation-time result rechecked. Original predictions and previous results are preserved in the archive export.')
            if completed:
                status_filter=st.selectbox('Show results',['All','🟢 HIT','🔴 ✕'],key='finished_filter')
                shown=[x for x in completed if status_filter=='All' or x['Status']==status_filter]
                st.dataframe(pd.DataFrame(shown).drop(columns=['_kickoff_sort'],errors='ignore'),hide_index=True,use_container_width=True,
                             column_config={'Status':st.column_config.TextColumn(width='small'),
                                            'Predicted score':st.column_config.TextColumn(width='small'),
                                            'Actual score':st.column_config.TextColumn(width='small')})
            else:
                st.info('No verified finished predictions are stored yet. Results will appear after a pre-match prediction is saved and the final score is checked.')
    if view=='home':
        st.markdown('<section class="studio-start"><div class="studio-eyebrow">YOUR MATCHDAY WORKFLOW</div><h2>Two matches.<span>Five exact-score doubles.</span></h2><p>Choose your matches, explore the research, and record your predictions before kickoff.</p></section>',unsafe_allow_html=True)
        st.button('⭐ Today\'s pair: Bet 1 top 5 + Bet 2 top 10 exact-score doubles',key='studio_v47',type='primary',use_container_width=True,on_click=_navigate_to,args=('v47',))
        st.caption('One pair a day, locked 20 minutes before the first kickoff after lineups, with real bookmaker prices, a match-research dossier and its real record in wins and units.')
        _studio_actions=st.columns(2,gap='small')
        with _studio_actions[0]:
            st.button('✨ AI Auto Select',key='studio_auto',type='primary',use_container_width=True,on_click=_open_double_mode,args=('AI Auto Select',))
            st.caption('Rank researched fixtures and choose the model’s leading pair.')
        with _studio_actions[1]:
            st.button('🎛️ Manual Select',key='studio_manual',use_container_width=True,on_click=_open_double_mode,args=('Manual Select',))
            st.caption('Choose two matches yourself and calculate five exact-score doubles.')
        st.caption('Research uses the existing verified provider history. Pending scores never count as wins.')
        c1,c2,c3,c4=st.columns(4)
        c1.metric('Upcoming fixtures',len(rows));c2.metric('Modelled fixtures',sum(bool(r['result']) for r in rows))
        c3.metric('Competitions loaded',len(histories));c4.metric('Saved forecasts',len(load(conn)) if conn else 'N/A')
        st.markdown('<div class="zz-section-title">Your prediction workspace</div>',unsafe_allow_html=True)
        feature_cols=st.columns(3,gap='small')
        with feature_cols[0]:
            st.button('🧠 Deep Research AI',key='feature_research',use_container_width=True,on_click=_navigate_to,args=('deep',))
        with feature_cols[1]:
            st.button('📊 Prediction History',key='feature_history',use_container_width=True,on_click=_navigate_to,args=('archive',))
        with feature_cols[2]:
            st.button('✅ Real Performance',key='feature_performance',use_container_width=True,on_click=_navigate_to,args=('finished',))
        st.markdown('<div class="zz-section-title">⚽ Upcoming match previews</div>',unsafe_allow_html=True)
        dashboard_rows=[r for r in rows if r.get('result') and r.get('kickoff') and datetime.fromisoformat(r['kickoff'].replace('Z','+00:00')).astimezone(timezone.utc) >= datetime.now(timezone.utc)][:3]
        if not dashboard_rows:
            st.caption('No prediction-ready fixtures available right now. Check the worldwide finder or upcoming predictions below.')
        for preview in dashboard_rows:
            match=preview['fixture']
            pred=preview['result']
            best=pred['scores'][0]
            home=match['homeTeam'].get('shortName') or match['homeTeam'].get('name','Home')
            away=match['awayTeam'].get('shortName') or match['awayTeam'].get('name','Away')
            import html
            # A modal exact score and the most likely 1X2 outcome are different
            # statistics. Showing both avoids implying that a 1-1 forecast means
            # the draw is the most likely outcome.
            _outcomes=[('Home win',pred['home_win']),('Draw',pred['draw']),('Away win',pred['away_win'])]
            _favourite=max(_outcomes,key=lambda pair:pair[1])
            _alternatives=' · '.join(f'{h}–{a} {p:.1%}' for h,a,p in pred['scores'][:3])
            _confidence_note='Limited historical evidence' if pred.get('data_quality')=='limited' else 'Model-based estimate'
            st.markdown('<div class="zz-match-card"><div class="zz-match-top">🏟️ '+html.escape(str(preview.get('league','Football')))+' · '+html.escape(sydney_kickoff(preview.get('kickoff','')))+'</div><div class="zz-match-teams">'+html.escape(home)+' &nbsp; VS &nbsp; '+html.escape(away)+'</div><div style="text-align:center"><span class="zz-match-score">'+str(best[0])+' – '+str(best[1])+'</span></div><div class="zz-match-meta">Most likely exact score: '+f'{best[2]:.1%}'+' · Home '+f"{pred['home_win']:.0%}"+' · Draw '+f"{pred['draw']:.0%}"+' · Away '+f"{pred['away_win']:.0%}"+'</div><div class="zz-match-meta" style="margin-top:9px;color:#e6ddff">Top 3 scores: '+html.escape(_alternatives)+'</div><div class="zz-match-meta" style="margin-top:7px">Most likely match outcome: '+html.escape(_favourite[0])+' '+f'{_favourite[1]:.0%}'+' · '+html.escape(_confidence_note)+'</div></div>',unsafe_allow_html=True)
    # Exactly one evidence-based daily feature, selected only from fixtures on today's Sydney date.
    if view == 'home':
        st.subheader('🏆 Featured Game of the Day')
        st.caption('One researched fixture stays featured through kickoff and live play. It changes only after verified completion or cancellation; next choice is ranked by historical evidence.')
        if _featured:
            dm,dp=_featured['fixture'],_featured['result']
            top=dp['scores'][0]
            st.markdown('### '+str(dm['homeTeam'].get('name','Home'))+' vs '+str(dm['awayTeam'].get('name','Away')))
            st.caption(str(_featured.get('league','Football'))+' · '+sydney_kickoff(_featured['kickoff']))
            dcols=st.columns(3)
            dcols[0].metric('Predicted exact score',f"{top[0]}–{top[1]}")
            dcols[1].metric('Score probability',f"{top[2]:.1%}")
            dcols[2].metric('Data quality',str(dp.get('data_quality','unknown')).title())
            winner=max([('Home win',dp.get('home_win',0)),('Draw',dp.get('draw',0)),('Away win',dp.get('away_win',0))],key=lambda x:x[1])
            st.markdown(f"**Predicted result: {winner[0]} ({winner[1]:.1%})**")
            st.bar_chart(pd.DataFrame({'Probability (%)':[round(dp.get('home_win',0)*100,1),round(dp.get('draw',0)*100,1),round(dp.get('away_win',0)*100,1)]},index=['Home win','Draw','Away win']))
            st.caption('Research: venue form, last 10 matches, available H2H and modelled expected goals. Injuries and confirmed lineups are not verified.')
            with st.expander('🩺 Verified lineups and player availability', expanded=False):
                st.caption('API-Football provider data only. This information is shown for research and does not silently change the prediction.')
                if dm.get('provider') != 'API-Football':
                    st.info('Verified player reports are available only for API-Football fixtures.')
                elif not secondary_key:
                    st.info('API_FOOTBALL_KEY is needed to check official provider records.')
                else:
                    from time import time as _news_time
                    _news_key=str(dm.get('id'))
                    _news_cache=st.session_state.setdefault('ziczac_featured_team_news',{})
                    _news_item=_news_cache.get(_news_key)
                    if st.button('🔄 Check team news',key='featured_news_refresh'):
                        _news_item=None
                    if _news_item is None or _news_time()-_news_item['time']>900:
                        try:
                            _news_report=pre_match_report(secondary_key,dm)
                        except Exception as exc:
                            _news_report={'available':False,'reason':'Provider request failed: '+str(exc)[:160]}
                        _news_item={'time':_news_time(),'report':_news_report}
                        _news_cache[_news_key]=_news_item
                    _news=_news_item['report']
                    if not _news.get('available'):
                        st.info(_news.get('reason','No verified data available.'))
                    else:
                        st.caption('Provider checked: '+sydney_timestamp(_news.get('checked_at'))+' · Cached up to 15 minutes')
                        if _news['lineups']:
                            for _lineup in _news['lineups']:
                                st.markdown('**'+str(_lineup['team'])+'** · '+('Confirmed XI' if _lineup['confirmed'] else 'Partial lineup')+' · '+str(_lineup.get('formation') or 'Formation unavailable'))
                                st.write(', '.join(_lineup['starters']))
                        else:
                            st.info('No confirmed starting XI returned yet. This is not evidence that the lineup is unavailable permanently.')
                        if _news['injuries']:
                            st.markdown('**Reported injuries / unavailable players**')
                            st.dataframe(pd.DataFrame(_news['injuries']),hide_index=True,use_container_width=True)
                        else:
                            st.caption('No injury records returned; this does not mean every player is fit.')
                        for _warning in _news['warnings']:
                            st.warning(_warning)
            with st.expander('🔬 Detailed research',expanded=False):
                st.write('Expected goals:',round(dp.get('home_xg',0),2),'home ·',round(dp.get('away_xg',0),2),'away')
                st.write('Recent home games:',len(dp.get('home_home10',[])),'· Recent away games:',len(dp.get('away_away10',[])))
                st.write('Head-to-head records:',len(dp.get('h2h_last10',[])))
                st.dataframe(pd.DataFrame([{'Score':f'{h}–{a}','Probability':f'{p:.1%}'} for h,a,p in dp['scores'][:10]]),hide_index=True,use_container_width=True)
        else:
            st.info('No prediction-ready upcoming match is available. The featured game will appear when verified history is available.')
    st.caption('Model probabilities are estimates, not guaranteed results. Use the tabs below for full analysis.')
    st.caption('New analysis: last 10 overall, last 10 home/away, available H2H, and two mathematical goal estimators. These changes require walk-forward backtesting before any improvement in accuracy can be claimed.')
    st.caption({'home':'🏠 Home · Upcoming matches','predict':'🎯 Predict · Match analysis','deep':'🧠 Deep Research · Match-specific analysis','doubles':'🔗 Doubles · Combined predictions','archive':'📊 Archive · Results and backtesting','finished':'🏁 Finished · Verified final scores and prediction accuracy','private':'🔒 Private · Access settings','more':'☰ More · Model information'}[view])
    tabs=[st.container() for _ in range(7)]

    def match_name(m):return f"{m['homeTeam'].get('shortName') or m['homeTeam'].get('name','Home')} vs {m['awayTeam'].get('shortName') or m['awayTeam'].get('name','Away')}"
    if view in ['home','predict']:
        with tabs[0]:
            if view == 'predict':
                from daily_pick_ui import render as render_prediction_of_the_day
                render_prediction_of_the_day(st, eligible, st.session_state,
                                             api_key=secondary_key)
                with st.expander('🔬 V10 · Frozen research accuracy & five doubles'):
                    from v10_status_ui import render as render_v10_status
                    render_v10_status(st,compact=True)
                st.divider()
            st.subheader('🔴 Live scores · Your predicted matches')
            st.caption('Live API-Football scores are matched only to fixtures predicted by ZicZac. Scores are not predictions.')
            if st.button('🔄 Refresh live scores', key='refresh_predicted_live_scores'):
                st.session_state.pop('ziczac_live_snapshot', None)
            if not secondary_key:
                st.info('Set API_FOOTBALL_KEY in Streamlit secrets to enable verified live scores.')
            else:
                from time import time as _live_now
                snapshot=st.session_state.get('ziczac_live_snapshot')
                if snapshot is None or _live_now()-snapshot['checked_at'] >= 60:
                    try:
                        live_matches, tracked=live_predicted_scores(secondary_key, rows)
                        snapshot={'checked_at':_live_now(), 'matches':live_matches, 'tracked':tracked, 'error':None}
                        st.session_state['ziczac_live_snapshot']=snapshot
                    except Exception as exc:
                        snapshot={'checked_at':_live_now(), 'matches':[], 'tracked':0, 'error':str(exc)}
                        st.session_state['ziczac_live_snapshot']=snapshot
                if snapshot['error']:
                    st.warning('Live score service unavailable: '+snapshot['error'])
                elif snapshot['matches']:
                    for game in snapshot['matches']:
                        st.markdown(f"**{game['home']} vs {game['away']}** · 🔴 {game['status']}")
                        st.markdown(f"**Live {game['live']}** · ZicZac predicted **{game['predicted']}**")
                else:
                    st.info('No predicted API-Football matches are currently live. Other providers are not covered by this live scoreboard.')
                st.caption(f"Checked {datetime.fromtimestamp(snapshot['checked_at'], SYDNEY).strftime('%I:%M:%S %p')} Sydney · Refresh for latest scores · {snapshot['tracked']} API-Football predictions tracked.")
            st.divider()

            st.caption('Prediction dates use Sydney local time. Worldwide selected matches appear here after successful history analysis.')
            pred_window=st.session_state.get('prediction_window','Tomorrow')
            st.caption('Date selection is shared with Worldwide Match Finder above.')
            pred_start=today+timedelta(days=1) if pred_window=='Tomorrow' else today
            pred_span={'Today':1,'Tomorrow':1,'Next 3 days':3,'Next 7 days':7,'Next 14 days':14}[pred_window]
            def in_prediction_window(r):
                try:
                    dt=datetime.fromisoformat(r['kickoff'].replace('Z','+00:00')).astimezone(SYDNEY)
                    return pred_start<=dt.date()<pred_start+timedelta(days=pred_span)
                except (ValueError,KeyError,TypeError):return False
            visible_predictions=[r for r in rows if r.get('result') and in_prediction_window(r)]
            visible_fixtures=[r for r in rows if in_prediction_window(r)]
            st.caption(f'{len(visible_fixtures)} fixtures in monitored/modelled competitions · {len(visible_predictions)} prediction-ready matches for {pred_window.lower()}.')
            if visible_fixtures and not visible_predictions:
                st.warning('Fixtures exist for this date, but the available historical data is insufficient for the prediction model.')
            if not visible_predictions:st.info('No prediction-ready matches for this period from the available API history. Try another date or analyse a worldwide fixture above; this does not mean no football is scheduled.')
            if visible_fixtures:
                with st.expander('Show scheduled fixtures without predictions'):
                    for r in visible_fixtures:
                        if not r.get('result'):
                            st.write(f"{fixture_label(r)} — insufficient verified history")
            for r in visible_predictions[:max_games]:
                m,p=r['fixture'],r['result']
                with st.container(border=True):
                    st.caption(f"{r['league']} · {sydney_kickoff(r['kickoff'])}")
                    st.subheader(match_name(m))
                    if p is None:st.info('Insufficient historical results for this fixture.');continue
                    if p.get('market_used'):
                        st.caption('Market-assisted V8 · verified pre-match 1X2 and over/under 2.5 prices')
                    elif _forecast_variant == 'archived_market_v8':
                        st.caption('Form-only V8 · market adjustment unavailable for this fixture')
                    best=p['scores'][0]
                    cols=st.columns(5)
                    for col,label,val in zip(cols,['Top exact score','Home win','Draw','Away win','Expected goals'],
                                             [f'{best[0]}–{best[1]} ({best[2]:.1%})',f"{p['home_win']:.1%}",f"{p['draw']:.1%}",f"{p['away_win']:.1%}",f"{p['home_xg']:.2f} / {p['away_xg']:.2f}"]):col.metric(label,val)
                    with st.expander('Top 10 exact scores · human-style reasoning · recent form'):
                        st.dataframe(pd.DataFrame([{'Score':f'{h}-{a}','Probability %':round(q*100,2)} for h,a,q in p['scores']]),hide_index=True,use_container_width=True)
                        for note in context_review(m,p,r.get('past',histories.get(r['league'],[]))):st.write('• '+note)
                        st.dataframe(pd.DataFrame([{'Team':'Home · last 10 overall',**p['home_stats']},{'Team':'Away · last 10 overall',**p['away_stats']},{'Team':'Home · last 10 at home',**(p.get('home_venue_stats') or {})},{'Team':'Away · last 10 away',**(p.get('away_venue_stats') or {})}]),hide_index=True,use_container_width=True)
                        st.caption('Last 10 is the maximum available per team and venue. Results are shown newest first. Venue averages are shrunk toward overall form for smaller samples.')
                        col_h,col_a=st.columns(2)
                        with col_h:
                            st.markdown('**Home team — previous 10 matches**')
                            st.dataframe(pd.DataFrame(p.get('home_last10',[])),hide_index=True,use_container_width=True)
                            st.markdown('**Home team — previous 10 home matches**')
                            st.dataframe(pd.DataFrame(p.get('home_home10',[])),hide_index=True,use_container_width=True)
                        with col_a:
                            st.markdown('**Away team — previous 10 matches**')
                            st.dataframe(pd.DataFrame(p.get('away_last10',[])),hide_index=True,use_container_width=True)
                            st.markdown('**Away team — previous 10 away matches**')
                            st.dataframe(pd.DataFrame(p.get('away_away10',[])),hide_index=True,use_container_width=True)
                        st.markdown('**Last 10 head-to-head meetings (if available)**')
                        if p.get('h2h_last10'):
                            st.dataframe(pd.DataFrame(p['h2h_last10']),hide_index=True,use_container_width=True)
                            st.caption('H2H goals are oriented to the upcoming home/away teams, even if prior meetings used the opposite venue.')
                        else:
                            st.caption('No verified head-to-head matches in the accessible history.')
                        st.markdown('**Preserved and new-model comparison**')
                        _comparison=[]
                        for _name,_summary in [('Preserved model',p.get('baseline_reference')),('New fitted model',p.get('candidate_summary'))]:
                            if _summary:
                                _comparison.append({'Model':_name,'Score':'-'.join(map(str,_summary.get('predicted_score',[]))), 'Score probability':_summary.get('score_probability'),'Version':_summary.get('model_version')})
                        if _comparison:
                            st.dataframe(pd.DataFrame(_comparison),hide_index=True,use_container_width=True)
                        st.markdown('**Mathematical model comparison**')
                        methods=p.get('methods',{})
                        if methods:
                            st.dataframe(pd.DataFrame([{'Estimator':name,'Expected home goals':round(vals[0],2),'Expected away goals':round(vals[1],2)} for name,vals in methods.items()]+[{'Estimator':'Blended forecast','Expected home goals':round(p['home_xg'],2),'Expected away goals':round(p['away_xg'],2)}]),hide_index=True,use_container_width=True)
                        st.caption('Data quality: '+str(p.get('data_quality','unknown'))+' · Model: '+str(p.get('model_version','legacy'))+'. H2H is descriptive, not an extra goal multiplier. Injuries and lineups are not independently verified.')
    if view in ['doubles']:
        with st.expander('Previous forecasts · revised five doubles'):
            from revision_ui import render_revision_panel
            render_revision_panel(st, _revision_status, sydney_kickoff, _retry_archive_revisions)
        with tabs[1]:
            st.subheader('Five highest-probability double-chance selections')
            st.caption('1X = home or draw · X2 = away or draw · 12 = either team wins. These are NOT exact-score doubles.')
            picks=ranked_double_chance(rows,min_prob)
            if not picks:st.info('Not enough eligible fixtures at the selected probability threshold. Reduce the threshold or extend the date range.')
            else:
                st.dataframe(pd.DataFrame([{'Fixture':match_name(x['fixture']),'Market':x['selection'],'Model probability':f"{x['probability']:.1%}",'Kickoff (Sydney)':sydney_kickoff(x['kickoff']),'Competition':x['league']} for x in picks]),hide_index=True,use_container_width=True)
                st.caption('Selections are ranked by the model, not verified bookmaker odds or guaranteed wins.')
    if view in ['doubles']:
        with tabs[2]:
            st.subheader('Five two-leg double combinations')
            st.caption('Each double combines two different matches. The displayed joint probability multiplies model probabilities and assumes independence; real outcomes may be correlated.')
            pairs=five_two_leg_doubles(rows)
            if not pairs:st.info('At least two eligible upcoming fixtures are required.')
            else:
                st.dataframe(pd.DataFrame([{'Double':i+1,'Leg 1':f"{match_name(x['leg1']['fixture'])} · {x['leg1']['selection']}",
                  'Leg 2':f"{match_name(x['leg2']['fixture'])} · {x['leg2']['selection']}",
                  'Estimated joint probability':f"{x['joint_probability_independent']:.1%}"} for i,x in enumerate(pairs)]),hide_index=True,use_container_width=True)
                st.caption('The top combinations may reuse individual fixtures across different doubles. These are not five independent opportunities.')
    if view in ['archive']:
        from ledger_ui import render_ledger
        render_ledger(st,_ledger_status,_ledger_report)
        with tabs[3]:
            st.subheader('Historical walk-forward validation')
            st.write('For each completed match, the model uses only results strictly earlier than kickoff. This avoids using future results to predict past games.')
            league=st.selectbox('Backtest competition',list(histories),key='bt_league') if histories else None
            if league and st.button('Run backtest'):
                with st.spinner('Comparing original and uncertainty-regularized models on identical past fixtures...'):
                    records=backtest(histories[league],min_prior=35,max_tests=120,variant='regularized')
                    baseline_records=backtest(histories[league],min_prior=35,max_tests=120,variant='baseline')
                summary=summarize_backtest(records)
                baseline_summary=summarize_backtest(baseline_records)
                if summary and baseline_summary:
                    st.markdown('**Model comparison · lower Brier and goals MAE are better**')
                    st.dataframe(pd.DataFrame([
                        {'Model':'Original baseline','Matches':baseline_summary['matches'],
                         'Exact-score hit rate':f"{baseline_summary['exact_score_accuracy']:.1%}",
                         '1X2 accuracy':f"{baseline_summary['result_accuracy']:.1%}",
                         'Brier':round(baseline_summary['mean_brier'],4),
                         'Goals MAE':round(baseline_summary['mean_absolute_goal_error'],3)},
                        {'Model':'Regularized candidate','Matches':summary['matches'],
                         'Exact-score hit rate':f"{summary['exact_score_accuracy']:.1%}",
                         '1X2 accuracy':f"{summary['result_accuracy']:.1%}",
                         'Brier':round(summary['mean_brier'],4),
                         'Goals MAE':round(summary['mean_absolute_goal_error'],3)}]),
                        hide_index=True,use_container_width=True)
                    if summary['mean_brier']>=baseline_summary['mean_brier']:
                        st.warning('The regularized candidate did not improve the 1X2 Brier score on this test. Do not interpret it as an accuracy improvement.')
                    else:
                        st.info('The regularized candidate had a lower Brier score on this historical sample. This does not establish future improvement.')
                    if summary['matches']<50:
                        st.warning('Small backtest sample. Avoid choosing a model based on these results alone.')
                if not summary:st.warning('Not enough accessible completed matches with prior team history for a valid backtest.')
                else:
                    st.caption(f"Tested {summary['matches']} historical matches from the accessible API history. Not an independent future guarantee.")
                    cols=st.columns(4)
                    cols[0].metric('Exact-score hit rate',f"{summary['exact_score_accuracy']:.1%}")
                    cols[1].metric('1X2 result accuracy',f"{summary['result_accuracy']:.1%}")
                    cols[2].metric('Brier score (lower better)',f"{summary['mean_brier']:.3f}")
                    cols[3].metric('Goals MAE (lower better)',f"{summary['mean_absolute_goal_error']:.2f}")
                    df=pd.DataFrame(records)
                    st.dataframe(df,hide_index=True,use_container_width=True)
                    st.download_button('Download backtest CSV',df.to_csv(index=False).encode(),'backtest.csv','text/csv')
    if view in ['archive']:
        with tabs[4]:
            st.subheader('📊 Prediction Accuracy Dashboard')
            st.caption('Only saved forecasts with verified final scores count. Pending matches are excluded. Local storage on free Streamlit hosting can reset.')
            if conn:
                archive=pd.DataFrame(load(conn))
                if archive.empty:
                    st.info('No saved predictions yet.')
                else:
                    def score_outcome(score):
                        try:
                            h,a=map(int,str(score).split('-'))
                            return 'Home' if h>a else 'Away' if a>h else 'Draw'
                        except (ValueError,TypeError):
                            return None
                    _pre_match=pd.to_datetime(archive['saved_at'],utc=True,errors='coerce') < pd.to_datetime(archive['kickoff'],utc=True,errors='coerce')
                    completed=archive[_pre_match & archive['actual_score'].notna() & archive['verification_status'].eq('verified')].copy()
                    completed=completed[completed['actual_score'].apply(score_outcome).notna()].copy()
                    total=len(archive)
                    resolved=len(completed)
                    if resolved:
                        completed['exact_hit']=completed['predicted_score']==completed['actual_score']
                        completed['result_hit']=completed[['home_prob','draw_prob','away_prob']].idxmax(axis=1).map({'home_prob':'Home','draw_prob':'Draw','away_prob':'Away'})==completed['actual_score'].apply(score_outcome)
                        def top_five_hit(r):
                            try:
                                scores=json.loads(r['scores_json'] or '[]')
                                return r['actual_score'] in {f"{int(x[0])}-{int(x[1])}" for x in scores[:5]}
                            except (ValueError,TypeError,IndexError):
                                return False
                        completed['top5_hit']=completed.apply(top_five_hit,axis=1)
                        cols=st.columns(4)
                        cols[0].metric('Completed matches',resolved)
                        cols[1].metric('Exact-score hit rate',f"{completed['exact_hit'].mean():.1%}")
                        cols[2].metric('1X2 result accuracy',f"{completed['result_hit'].mean():.1%}")
                        cols[3].metric('Top-five score hit rate',f"{completed['top5_hit'].mean():.1%}")
                        st.caption(f'{total-resolved} forecasts awaiting results. Rates are based only on {resolved} completed matches.')
                        st.subheader('✅ Correct predictions · ❌ Wrong predictions')
                        st.caption('Exact score means both teams’ predicted goals matched the verified final score. Match result (1X2) means only the winner/draw was correct.')
                        accuracy_type=st.radio('What should count as correct?', ['Exact score','Match result (1X2)','Top 5 exact scores'],horizontal=True,key='accuracy_type')
                        hit_column={'Exact score':'exact_hit','Match result (1X2)':'result_hit','Top 5 exact scores':'top5_hit'}[accuracy_type]
                        correct_count=int(completed[hit_column].sum())
                        wrong_count=resolved-correct_count
                        c_ok,c_bad,c_pending=st.columns(3)
                        c_ok.metric('✅ Correct',correct_count)
                        c_bad.metric('❌ Wrong',wrong_count)
                        c_pending.metric('⏳ Pending',total-resolved)
                        accuracy_filter=st.radio('Show predictions', ['All completed','✅ Correct predictions','❌ Wrong predictions','⏳ Awaiting results'],horizontal=True,key='accuracy_filter')
                        details=archive.copy() if accuracy_filter=='⏳ Awaiting results' else completed.copy()
                        if accuracy_filter=='⏳ Awaiting results':
                            details=details[details['actual_score'].isna()].copy()
                        elif accuracy_filter=='✅ Correct predictions':
                            details=details[details[hit_column]].copy()
                        elif accuracy_filter=='❌ Wrong predictions':
                            details=details[~details[hit_column]].copy()
                        if details.empty:
                            st.info('No predictions found for this filter.')
                        else:
                            columns=['kickoff','league','home','away','predicted_score','actual_score']
                            if accuracy_filter!='⏳ Awaiting results':
                                columns+=['exact_hit','result_hit','top5_hit']
                            display=details[columns].copy()
                            display.columns=['Kickoff (UTC)','League','Home','Away','Predicted score','Final score']+(['Exact score correct','Result correct','Top-five correct'] if accuracy_filter!='⏳ Awaiting results' else [])
                            st.dataframe(display,hide_index=True,use_container_width=True)
                            st.download_button('Download selected predictions CSV',display.to_csv(index=False).encode(),'ziczac_prediction_results.csv','text/csv')
                        st.caption('Results are automatically classified only after a verified final score is stored. Unverified or missing results remain pending.')
                    else:
                        st.info(f'{total} forecasts saved; none has a verified final result yet. Accuracy is not available.')
                    st.caption('Exact-score doubles are not yet archived, so double accuracy is not included.')
                    st.dataframe(archive.drop(columns=['scores_json']),hide_index=True,use_container_width=True)
                    st.download_button('Download prediction archive CSV',archive.to_csv(index=False).encode(),'prediction_archive.csv','text/csv')
    if view in ['more']:
        with tabs[5]:
            st.subheader('Forecast methods and references')
            st.write('The new fitted research model estimates team attack, defence, venue effects and low-score behaviour. The default preserves the earlier exact-score model because the new candidate did not beat it on exact hits. You can compare both using Score model in the sidebar.')
            st.markdown('Public references: [ScoreGPT methodology](https://scoregpt.app/methodology), [Forebet](https://www.forebet.com/faq/), [Opta Analyst](https://theanalyst.com/articles/opta-football-predictions), and [Dixon–Coles](https://doi.org/10.1111/1467-9876.00065).')
            st.markdown('Evidence and structured-output references: [OpenAI / ChatGPT](https://developers.openai.com/api/docs/guides/structured-outputs), [Claude](https://platform.claude.com/docs/en/build-with-claude/citations), [DeepSeek](https://api-docs.deepseek.com/guides/json_mode/), and [Gemini](https://aistudio.google.com/docs/structured-output).')
            st.caption('These are methodological references. The contributors producing the numerical probabilities are the named local statistical models. External AI APIs and proprietary prediction feeds are not connected.')
            st.markdown('''**Mathematical model:** Recency-weighted goals scored/conceded, venue-specific shrinkage, league home/away baselines, regularized expected-goal estimates and a normalized independent Poisson score matrix.\n\n**Human-style analysis:** Transparent rule-based commentary on relative strengths, sample sizes and uncertainty. It does **not** use an LLM, live injuries, verified lineups, bookmaker odds or premium xG data.\n\n**Backtesting:** Walk-forward evaluation of exact scores, match outcomes, Brier score and goal error. In-sample tuning on these same matches would overstate performance.\n\n**Limitations:** Data availability varies by league, free plan and season. Small samples, lineup changes, correlated matches and model miscalibration can make predictions inaccurate. No score can be guaranteed.''')
        st.divider()
        st.caption('For information and research only. Probabilities are model estimates, not betting advice or guaranteed results.')

    if view in ['doubles']:
        with tabs[6]:
            st.button('🤖 Open separate AI Five-Double Studio',
                      use_container_width=True,key='open_ai_five_studio',
                      on_click=_navigate_to,args=('ai_five',))
            st.caption('Select two matches, compare the saved statistical model '
                       'with verified pre-match AI opinions and optionally '
                       'consult connected OpenAI, Gemini and other APIs.')
            from automatic_doubles_ui import render as render_auto_frozen
            render_auto_frozen(st)
            st.divider()
            with st.expander('🛡️ V17 high-confidence outcomes and evidence', expanded=False):
                from v17_confidence_ui import render as render_v17_confidence
                render_v17_confidence(st)
            st.divider()
            from hybrid_v13_ui import render as render_hybrid_v13
            from v8_doubles_ui import render as render_v8_doubles
            from market_double_v9_ui import render as render_v9_market_doubles
            render_hybrid_v13(st, eligible, histories, fixture_label)
            st.divider()
            render_v8_doubles(st, eligible, histories, fixture_label)
            render_v9_market_doubles(st, eligible, histories, fixture_label, secondary_key)
            st.divider()
            st.subheader('⚡ Five exact-score doubles')
            smart_mode=st.radio('Choose your selection mode',
                ['AI Auto Select', 'Manual Select'], horizontal=True,
                key='smart_double_mode', on_change=_sync_double_mode)
            if smart_mode == 'AI Auto Select':
                _fast_pair = rank_pairs([r for r in eligible if r.get('result')],
                                        limit=1, now=datetime.now(timezone.utc))
                if _fast_pair:
                    _leader = _fast_pair[0]
                    st.markdown('**🏆 AI-selected match pair · based on available researched fixtures**')
                    st.write('**Match 1:** ' + fixture_label(_leader['first']))
                    st.write('**Match 2:** ' + fixture_label(_leader['second']))
                    st.metric('Estimated five-double coverage',f"{_leader['coverage']:.2%}")
                    for _pos, _double in enumerate(_leader['doubles'],1):
                        with st.container(border=True):
                            st.markdown('**Double ' + str(_pos) + '**')
                            _left, _right = st.columns(2)
                            _left.metric('Match 1 exact score',_double['Score 1'])
                            _right.metric('Match 2 exact score',_double['Score 2'])
                            st.caption('Combined estimated probability: ' + f"{_double['Joint']:.2%}")
                    st.caption('Coverage is a model estimate, not a measured historical hit rate. Calculated from verified pre-match history with an independence assumption.')
                else:
                    st.info('No two researched same-day matches are ready in the monitored leagues. Use the discovery controls below to research more matches.')
            else:
                st.info('Manual mode: choose Match 1 and Match 2 below to generate your five exact-score combinations.')
            st.markdown('### 🔎 Fixture selection and additional research')
            st.caption('Filter leagues and choose fixtures below. Unresearched matches are never given invented probabilities.')
            if True:
                # Show future fixtures in Sydney time, nearest first; do not default
                # to arbitrary previously selected games several weeks away.
                def _double_local_time(r):
                    try:
                        return datetime.fromisoformat(r['kickoff'].replace('Z','+00:00')).astimezone(SYDNEY)
                    except (ValueError,TypeError,KeyError):
                        return datetime.max.replace(tzinfo=SYDNEY)
                tomorrow=today+timedelta(days=1)
                st.markdown('**📅 Upcoming matches — Sydney time**')
                double_window=st.selectbox('Show matches for',[
                    'Today','Tomorrow','Today + next 3 days','Today + next 7 days','Today + next 14 days','All upcoming'
                ],index=3,key='manual_double_window')
                window_days={'Today':1,'Tomorrow':1,'Today + next 3 days':4,'Today + next 7 days':8,'Today + next 14 days':15}.get(double_window)
                _window_start=tomorrow if double_window=='Tomorrow' else today
                # Include all available prediction-ready fixtures, not just the
                # initial eight preselected by the general analysis selector.
                all_pair_rows={str(r['fixture'].get('provider',''))+':'+str(r['fixture'].get('id','')):r
                               for r in rows if r.get('result')}
                # Doubles must NOT depend on the unrelated Worldwide Finder
                # date filter. Fetch the doubles window independently; otherwise
                # Tomorrow can be empty even while future games exist.
                _double_start=_window_start
                _double_span=min(window_days if window_days is not None else 15,16)
                @st.cache_data(ttl=3600,show_spinner=False)
                def _double_discovery(start,days,pro_key,sm_key):
                    found,warnings=worldwide(start,days)
                    if pro_key:
                        api_found,api_warnings=global_fixtures(pro_key,start,days)
                        found+=api_found
                        warnings+=api_warnings
                    if sm_key:
                        sm_found,sm_warnings=sportmonks_fixtures(sm_key,start,days)
                        found+=sm_found
                        warnings+=sm_warnings
                    unique={}
                    for ev in found:
                        identity=(str(ev.get('kickoff')),normalized_team(ev.get('home')),
                                  normalized_team(ev.get('away')))
                        # Prefer the API-Football event with a model-ready fixture.
                        if identity not in unique or ev.get('fixture'):
                            unique[identity]=ev
                    return list(unique.values()),warnings
                _double_events,_double_errors=_double_discovery(_double_start,_double_span,secondary_key if use_secondary else None,sportmonks_key)
                if _double_errors:
                    with st.expander('Fixture provider diagnostics'):
                        for _issue in _double_errors[:8]:
                            st.caption(str(_issue))
                # Include all independently discovered future fixtures, even
                # when the main worldwide finder is set to Today.
                _double_items=[{'event':ev,'name':f"{ev.get('home')} vs {ev.get('away')} · {ev.get('local')} · {ev.get('league')}",
                                'model':None} for ev in _double_events]
                for item in _double_items:
                    ev=item['event']
                    fixture=ev.get('fixture')
                    if not fixture:
                        # Discovery-only providers may not supply a compatible
                        # model fixture, but the user should still see teams.
                        _dt=ev.get('kickoff')
                        if not _dt:
                            continue
                        fixture={'id':ev.get('id'),'provider':ev.get('source','discovery'),
                                 'utcDate':_dt.astimezone(timezone.utc).isoformat(),
                                 'homeTeam':{'name':ev.get('home','Unknown home')},
                                 'awayTeam':{'name':ev.get('away','Unknown away')}}
                    if not fixture.get('utcDate'):
                        continue
                    row=st.session_state.get('worldwide_models',{}).get(item['name'],{}).get('row') or item.get('model')
                    if not row:
                        row={'fixture':fixture,'kickoff':fixture['utcDate'],
                             'league':ev.get('league','Unknown competition'),'result':None,
                             '_worldwide_event':ev,'_worldwide_name':item['name']}
                    key_id=str(fixture.get('provider',''))+':'+str(fixture.get('id',''))
                    if key_id not in all_pair_rows or (row.get('result') and not all_pair_rows[key_id].get('result')):
                        all_pair_rows[key_id]=row
                pair_candidates=sorted(all_pair_rows.values(),key=_double_local_time)
                pair_candidates=[r for r in pair_candidates
                                 if _double_local_time(r)>=datetime.now(SYDNEY)
                                 and _double_local_time(r).date()>=_window_start
                                 and (window_days is None or _double_local_time(r).date()<_window_start+timedelta(days=window_days))]
                st.markdown('**🏆 Choose your league and teams for the double**')
                if not pair_candidates:
                    st.warning('No upcoming fixtures returned for this date range. Check the provider diagnostics above or choose Next 14 days.')
                leagues=sorted({str(r.get('league','Unknown competition')) for r in pair_candidates})
                selected_double_league=st.selectbox('League',['All leagues']+leagues,key='double_league_filter')
                if selected_double_league!='All leagues':
                    pair_candidates=[r for r in pair_candidates if str(r.get('league','Unknown competition'))==selected_double_league]
                def _double_team_names(r):
                    fixture=r['fixture']
                    return (str(fixture.get('homeTeam',{}).get('name','')),str(fixture.get('awayTeam',{}).get('name','')))
                teams=sorted({team for r in pair_candidates for team in _double_team_names(r) if team})
                selected_double_team=st.selectbox('Team',['All teams']+teams,key='double_team_filter')
                if selected_double_team!='All teams':
                    pair_candidates=[r for r in pair_candidates if selected_double_team in _double_team_names(r)]
                st.caption(f'{len(pair_candidates)} available fixtures match your filters · {sum(bool(r.get("result")) for r in pair_candidates)} prediction-ready. Select two to run Pro research.')
                if len(pair_candidates)<2:
                    st.info('To build a two-match double, choose All teams or All leagues if this filter has fewer than two eligible fixtures.')
                if len(pair_candidates)<2:
                    st.info('Fewer than two fixtures were returned for this range. Try a longer range.')
                pair_options={fixture_label(r):r for r in pair_candidates}
                pair_names=list(pair_options)
                first_name=st.selectbox('Match 1',pair_names,key='manual_double_first_'+str(selected_double_league)+'_'+str(selected_double_team),
                                        index=0 if pair_names else None,
                                        placeholder='Choose an upcoming match')
                pair_clock=datetime.now(timezone.utc)
                second_names=[name for name in pair_names if first_name is not None
                              and not pair_issue(pair_options[first_name],pair_options[name],
                                                 now=pair_clock,same_day=False)]
                second_name=st.selectbox('Match 2',second_names,key='manual_double_second_'+str(selected_double_league)+'_'+str(selected_double_team),
                                         index=0 if second_names else None,
                                         placeholder='Choose a different match')
                if first_name is None or second_name is None:
                    st.caption('Select two upcoming matches involving four different teams.')
                else:
                    st.caption('Match 1: '+_double_local_time(pair_options[first_name]).strftime('%a %d %b, %I:%M %p')+' Sydney · Match 2: '+_double_local_time(pair_options[second_name]).strftime('%a %d %b, %I:%M %p')+' Sydney')
                # Reuse the cached Pro research across navigation and reruns.
                # Automatically prepare a small bounded set of fixtures for
                # five doubles; never call the provider for every global match.
                if secondary_key:
                    _research_attempts=0
                    for _name,_candidate in list(pair_options.items()):
                        if _research_attempts>=4:
                            break
                        if _candidate.get('result') or not _candidate.get('_worldwide_event'):
                            continue
                        _event=_candidate['_worldwide_event']
                        if _event.get('source')!='API-Football':
                            continue
                        _research_attempts+=1
                        _researched,_research_error=_cached_pro_worldwide(secondary_key,_event,_forecast_variant)
                        if _researched:
                            pair_options[_name]=_researched
                        elif _research_error:
                            st.caption('Research unavailable for '+_name+': '+str(_research_error)[:120])
                # Model selected worldwide fixtures on demand; do not hide them beforehand.
                if first_name is not None and second_name is not None and secondary_key:
                    for selected_name in (first_name,second_name):
                        selected_row=pair_options[selected_name]
                        if selected_row.get('result') or not selected_row.get('_worldwide_event'):
                            continue
                        ev=selected_row['_worldwide_event']
                        if ev.get('source')!='API-Football':
                            continue
                        with st.spinner('Pro researching '+selected_name+'…'):
                            researched,error=_cached_pro_worldwide(secondary_key,ev,_forecast_variant)
                        st.session_state.setdefault('worldwide_models',{})[selected_row['_worldwide_name']]={'row':researched,'error':error}
                        if researched:
                            pair_options[selected_name]=researched
                        else:
                            st.warning(f"{selected_name}: {error}")
                manual_options=[]
                if first_name is not None and second_name is not None:
                    first=pair_options[first_name]
                    second=pair_options[second_name]
                    issue=pair_issue(first,second,now=datetime.now(timezone.utc),same_day=False)
                    if issue:
                        st.info(issue)
                    elif not first.get('result') or not second.get('result'):
                        st.info('Both matches need verified history before five exact-score doubles can be calculated.')
                    else:
                        manual_options=five_doubles(first,second)
                        if len(manual_options)!=5:
                            st.info('The models do not supply enough valid score probabilities for five distinct doubles.')
                if len(manual_options)==5:
                    _coverage=score_coverage(manual_options)
                    st.markdown('**Five highest-probability exact-score doubles for your two chosen matches**')
                    st.caption(f"Coverage: {_coverage['match_1_scores']} different Match 1 scores · {_coverage['match_2_scores']} different Match 2 scores · {_coverage['distinct_exact_score_pairs']} exact pairs. Only a score pair in the SAME double counts as a win. The five distinct score pairs maximize their combined model probability for these two matches, assuming independence.")
                    st.metric('Estimated coverage of these five doubles',f"{sum(o['Joint'] for o in manual_options):.2%}")
                    st.write(f"**Match 1:** {first_name}")
                    st.write(f"**Match 2:** {second_name}")
                    manual_df=pd.DataFrame([{'Rank':i+1,'Match 1 score':o['Score 1'],
                        'Match 2 score':o['Score 2'],'Match 1 probability':f"{o['P1']:.2%}",
                        'Match 2 probability':f"{o['P2']:.2%}",
                        'Double probability':f"{o['Joint']:.3%}"} for i,o in enumerate(manual_options[:5])])
                    st.markdown('##### 📱 Your five doubles · mobile-friendly')
                    def _short_match_label(match_name):
                        # Fixture labels contain "Home vs Away · date"; retain
                        # the teams and abbreviate long names for narrow phones.
                        teams=str(match_name or '').split(' · ',1)[0].split(' vs ',1)
                        if len(teams)!=2:
                            return str(match_name or 'Match')[:28]
                        def _short_team(name):
                            name=name.strip()
                            if len(name)<=14:
                                return name
                            words=name.split()
                            shortened=' '.join(w for w in words if w.lower() not in
                                ('fc','cf','afc','football','club','united','athletic','sporting'))
                            return (shortened if 0<len(shortened)<=14 else name[:13]+'…')
                        return _short_team(teams[0])+' vs '+_short_team(teams[1])
                    _first_label=_short_match_label(first_name)
                    _second_label=_short_match_label(second_name)
                    for _i,_o in enumerate(manual_options[:5],1):
                        with st.container(border=True):
                            st.markdown(f'**Double {_i}**')
                            _c1,_c2=st.columns(2)
                            _c1.metric(_first_label,_o['Score 1'])
                            _c2.metric(_second_label,_o['Score 2'])
                            st.caption(f"Match 1: {_o['P1']:.2%} · Match 2: {_o['P2']:.2%} · Combined: {_o['Joint']:.3%}")
                    with st.expander('Full doubles comparison table · swipe to inspect'):
                        st.dataframe(manual_df,hide_index=True,use_container_width=True)
                    st.download_button('Download my chosen match doubles',manual_df.to_csv(index=False).encode(),
                                       'my_selected_exact_score_doubles.csv','text/csv',key='manual_double_download')
                    # Save forecasts before kickoff; show settlement only from verified finished fixtures.
                    try:
                        _first=pair_options[first_name]
                        _second=pair_options[second_name]
                        if conn is not None and _ledger_status.get('original_saves_allowed',not bool(_database_url)):
                            _saved=save_double_snapshot(conn,_first,_second,manual_options)
                            if _saved:
                                from live_ledger import backup_after_changes
                                _double_backup=backup_after_changes(conn,_database_url)
                                if _double_backup.get('durable') and _double_backup.get('state')=='complete':
                                    st.caption('Five doubles saved and backed up in the central database.')
                                else:
                                    st.caption('Five doubles saved locally. Central backup is awaiting synchronization.')
                        elif conn is not None:
                            st.caption('Double saving is paused until the central archive can be restored, preserving any earlier original selections.')
                    except Exception as _exc:
                        st.caption('Double tracking unavailable: '+str(_exc))
            else:
                st.info('Select at least two fixtures in the match selector above to choose your own double.')
            with st.expander('📊 Double prediction accuracy · final scores'):
                if conn is None:
                    st.info('Prediction database unavailable on this server.')
                else:
                    _finished=(_game for _games in histories.values() for _game in _games)
                    _records=settle_doubles(conn,_finished)
                    _sets=[x['Set status'] for x in _records if x['Double']==1]
                    _won=_sets.count('Won')
                    _settled=_won+_sets.count('Lost')
                    st.metric('Winning five-double sets',f'{_won} / {_settled}',
                              help='A set wins when one of its five rows matches both verified regulation-time scores.')
                    st.caption(f"{_sets.count('Pending')} pending sets · {_sets.count('Incomplete')} incomplete archived sets")
                    if _records:
                        st.dataframe(pd.DataFrame(_records),hide_index=True,use_container_width=True)
                        st.download_button('Download double accuracy history',
                            pd.DataFrame(_records).to_csv(index=False).encode(),
                            'ziczac_double_accuracy.csv','text/csv',key='double_accuracy_export')
                    else:
                        st.info('No saved doubles yet.')
                    st.caption('Pending sets are waiting for two matching regulation-time results in loaded history. Snapshots use local SQLite, which may reset on ephemeral hosting. Historical accuracy cannot guarantee future wins.')

            st.divider()
            # The five-double generator uses the SAME future date window and
            # league/team filters as the match selector, not the unrelated
            # analysis-studio default selection (which may be weeks away).
            chosen_rows=[r for r in pair_options.values() if r.get('result') and r.get('result',{}).get('scores')]
            st.subheader('🧠 ZicZac Smart Double AI · experimental')
            st.caption('AI Auto Select ranks researched same-day fixtures by estimated probability covered by five distinct exact-score combinations. It does not scan unresearched fixtures or guarantee wins. Manual Select uses your two choices above.')
            if smart_mode=='AI Auto Select':
                smart_pairs=rank_pairs(chosen_rows,now=datetime.now(timezone.utc))
                if not smart_pairs:
                    st.info('No eligible pair of future model-ready fixtures with four distinct teams on the same Sydney date. Choose All leagues / All teams or extend the date range.')
                else:
                    smart=smart_pairs[0]
                    st.write('**AI selected Match 1:** '+fixture_label(smart['first']))
                    st.write('**AI selected Match 2:** '+fixture_label(smart['second']))
                    st.metric('Estimated probability of one of five exact doubles',f"{smart['coverage']:.2%}",
                        help='Model estimate assuming independent matches; not a measured historical win rate.')
                    smart_df=pd.DataFrame([{'Double':i+1,
                        'Match 1 score':o['Score 1'],'Match 2 score':o['Score 2'],
                        'Joint probability':f"{o['Joint']:.3%}"} for i,o in enumerate(smart['doubles'])])
                    st.dataframe(smart_df,use_container_width=True,hide_index=True)
                    st.download_button('Download Smart Double AI predictions',
                        smart_df.to_csv(index=False).encode(),'ziczac_smart_double_ai.csv',
                        'text/csv',key='smart_double_export')
                    st.caption(f"Compared {len(smart_pairs)} leading eligible fixture pairs. The ranking is experimental and does not prove improved accuracy.")
            else:
                st.info('Your manually chosen two matches and their five doubles are displayed above.')
            st.divider()
            st.subheader('Five model-ranked exact-score doubles from your selected fixtures')
            st.caption('An exact-score double requires BOTH matches to finish at the specified scores. These probabilities are usually low; they are estimates, not guarantees.')
            if len(chosen_rows)<2:
                st.info('At least two researched fixtures are required. Choose Today + next 7 days, All leagues and All teams, or select two API-Football fixtures for Pro research.')
            else:
                options=[]
                pair_clock=datetime.now(timezone.utc)
                for a,b in combinations(chosen_rows,2):
                    if pair_issue(a,b,now=pair_clock):
                        continue
                    picks=five_doubles(a,b)
                    if len(picks)!=5:
                        continue
                    for option in picks:
                        options.append({'Match 1':fixture_label(a),'Score 1':option['Score 1'],
                                        'Match 2':fixture_label(b),'Score 2':option['Score 2'],
                                        'Match 1 probability':option['P1'],'Match 2 probability':option['P2'],
                                        'Joint probability':option['Joint']})
                if not options:
                    st.info('No two researched fixtures are eligible for five doubles on the same Sydney date.')
                else:
                    options.sort(key=lambda x:x['Joint probability'],reverse=True)
                    best=options[:5]
                    st.caption('These are the five highest-probability distinct selections from the eligible fixture pairs. Each row requires both exact scores. Rows reusing matches are correlated; their probabilities must not be added across different fixture pairs.')
                    display=pd.DataFrame([{'Rank':i+1,'Match 1':o['Match 1'],'Exact score 1':o['Score 1'],
                        'Match 2':o['Match 2'],'Exact score 2':o['Score 2'],
                        'Score 1 probability':f"{o['Match 1 probability']:.2%}",
                        'Score 2 probability':f"{o['Match 2 probability']:.2%}",
                        'Combined probability':f"{o['Joint probability']:.3%}"} for i,o in enumerate(best)])
                    st.markdown('##### 📱 Five ranked doubles · no sideways scrolling')
                    for _rank,_o in enumerate(best,1):
                        with st.container(border=True):
                            st.markdown(f'**Double {_rank}**')
                            st.markdown('**Match 1:** '+_o['Match 1'])
                            st.markdown(f"**Predicted score:** {_o['Score 1']} · **Score probability:** {_o['Match 1 probability']:.2%}")
                            st.markdown('**Match 2:** '+_o['Match 2'])
                            st.markdown(f"**Predicted score:** {_o['Score 2']} · **Score probability:** {_o['Match 2 probability']:.2%}")
                            st.metric('Combined probability',f"{_o['Joint probability']:.3%}")
                    with st.expander('Full doubles table · swipe to inspect'):
                        st.dataframe(display,hide_index=True,use_container_width=True)
                    st.download_button('Download my five score doubles',display.to_csv(index=False).encode(),'exact_score_doubles.csv','text/csv')
                    st.caption('Joint probabilities multiply two modelled score probabilities assuming independence. Matches may be correlated, and the model may be miscalibrated.')
            st.subheader('Detailed home/away form and head-to-head')
            for r in chosen_rows:
                m,p=r['fixture'],r['result']
                past=r.get('past',histories.get(r['league'],[]))
                hid=m['homeTeam']['id'];aid=m['awayTeam']['id']
                def form(team_id,venue=None,n=10):
                    games=[]
                    for g in past:
                        if g.get('status')!='FINISHED':continue
                        h=g.get('homeTeam') or {};a=g.get('awayTeam') or {}
                        if team_id not in (h.get('id'),a.get('id')):continue
                        ishome=h.get('id')==team_id
                        if venue=='home' and not ishome:continue
                        if venue=='away' and ishome:continue
                        sc=(g.get('score') or {}).get('fullTime') or {}
                        x=sc.get('home');y=sc.get('away')
                        if not isinstance(x,int) or not isinstance(y,int):continue
                        gf,ga=(x,y) if ishome else (y,x)
                        games.append((g.get('utcDate',''),gf,ga))
                    games.sort(reverse=True)
                    games=games[:n]
                    return {'Matches':len(games),'Wins':sum(x>y for _,x,y in games),
                            'Draws':sum(x==y for _,x,y in games),'Losses':sum(x<y for _,x,y in games),
                            'Goals for':sum(x for _,x,y in games),'Goals against':sum(y for _,x,y in games),
                            'Last results':', '.join(f'{x}-{y}' for _,x,y in games)}
                with st.expander(f"Research: {fixture_label(r)}"):
                    st.write('**Last 10 matches and venue-specific form**')
                    st.dataframe(pd.DataFrame([
                        {'Team':m['homeTeam'].get('name'),'Split':'Overall',**form(hid)},
                        {'Team':m['homeTeam'].get('name'),'Split':'Home',**form(hid,'home')},
                        {'Team':m['awayTeam'].get('name'),'Split':'Overall',**form(aid)},
                        {'Team':m['awayTeam'].get('name'),'Split':'Away',**form(aid,'away')}]),hide_index=True,use_container_width=True)
                    h2h=[]
                    for g in past:
                        gh=(g.get('homeTeam') or {}).get('id');ga=(g.get('awayTeam') or {}).get('id')
                        if {gh,ga}!={hid,aid} or g.get('status')!='FINISHED':continue
                        sc=(g.get('score') or {}).get('fullTime') or {}
                        if isinstance(sc.get('home'),int) and isinstance(sc.get('away'),int):
                            h2h.append({'Date':g.get('utcDate','')[:10],
                                'Home':g['homeTeam'].get('name'),'Away':g['awayTeam'].get('name'),
                                'Final score':f"{sc['home']}-{sc['away']}"})
                    if h2h:st.dataframe(pd.DataFrame(sorted(h2h,key=lambda x:x['Date'],reverse=True)[:10]),hide_index=True,use_container_width=True)
                    else:st.info('No verified head-to-head games in the accessible competition history.')
                    st.write(f"**Modelled expected goals:** {p['home_xg']:.2f} home / {p['away_xg']:.2f} away")
                    st.write(f"**1X2:** Home {p['home_win']:.1%} · Draw {p['draw']:.1%} · Away {p['away_win']:.1%}")
                    st.dataframe(pd.DataFrame([{'Exact score':f'{h}-{a}','Estimated probability':f'{q:.2%}'} for h,a,q in p['scores'][:10]]),hide_index=True,use_container_width=True)
                    for note in context_review(m,p,past):st.write('• '+note)
            st.caption('Home/away and H2H use only accessible historical match data. Injuries, lineups, weather, travel and external scouting are NOT verified by this feature.')

