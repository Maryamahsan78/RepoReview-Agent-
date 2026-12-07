"""GitHub Repo Reviewer Agent (Streamlit). Run: streamlit run app.py
Secrets needed: GEMINI_API_KEY (required), GITHUB_TOKEN (optional, read-only public). Put them in Streamlit secrets or environment variables, never in the code."""
import os
import streamlit as st
from google import genai
import agent_core as ac

st.set_page_config(page_title='GitHub Repo Reviewer Agent', layout='wide')
MAX_PER_SESSION = 5


def secret(name):
    try: return st.secrets[name]
    except Exception: return os.environ.get(name)


@st.cache_data(ttl=3600, show_spinner=False)
def review_repo(repo):
    """Cached for one hour per repo, so repeated clicks do not use up the Gemini quota."""
    ac.configure(secret('GITHUB_TOKEN')); client = genai.Client(api_key=secret('GEMINI_API_KEY'))
    try: return ac.run_agent(client, repo)
    except Exception as e: return {'repo': repo, 'error': f'{type(e).__name__}: {str(e)[:200]}', 'calls': []}


st.title('GitHub Repo Reviewer Agent')
st.caption('Paste a **public** repository. An AI agent explores it with tools (README, files, commits, simple health checks) and writes a short review. It may only state what it saw through a tool, and you can see every tool it called. A learning project; the review is a helpful second opinion, not a verdict.')
if not secret('GEMINI_API_KEY'): st.error('GEMINI_API_KEY is not set. Add it to the Streamlit secrets (or an environment variable).'); st.stop()

st.session_state.setdefault('used', 0)
repo_in = st.text_input('Repository (owner/name or URL)', placeholder='https://github.com/Maryamahsan78/Smog_app')
go = st.button('Review', type='primary')
st.caption(f"Reviews used in this session: {st.session_state['used']}/{MAX_PER_SESSION}")

if go:
    repo = ac.parse_repo(repo_in)
    if not repo: st.warning('Please enter a repo like owner/name or a GitHub URL.')
    elif st.session_state['used'] >= MAX_PER_SESSION: st.warning('Session limit reached (this protects the free API quota). Refresh the page to start a new session.')
    else:
        with st.spinner(f'Agent is exploring {repo}...'): res = review_repo(repo)
        st.session_state['used'] += 1; st.session_state['result'] = res

res = st.session_state.get('result')
if res:
    if res.get('error'): st.error(res['error'])
    if res.get('review'):
        left, right = st.columns([3, 2])
        with left: st.subheader(f"Review: {res['repo']}"); st.markdown(res['review'])
        with right:
            st.subheader('Checklist the agent reported')
            label = {True: 'Found', False: 'Not found', None: 'Not checked'}
            rows = {k.replace('has_', '').replace('_', ' ').capitalize(): label[v] for k, v in res['facts'].items()}
            st.table(rows)
            st.caption('"Not found" means not found at the top level (or .github/workflows), not proof it does not exist.')
    if res.get('calls'):
        with st.expander(f"Tools the agent called ({len(res['calls'])})", expanded=True):
            for c in res['calls']: st.write(f"{c['step']}. `{c['tool']}` {c['args']} " + ('' if c['ok'] else f"-> error: {c['error']}"))
            if res.get('model'): st.caption(f"Model: {res['model']}")
