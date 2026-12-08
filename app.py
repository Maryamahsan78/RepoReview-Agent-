"""GitHub Repo Reviewer Agent (Streamlit). Run: streamlit run app.py
Secrets needed: GEMINI_API_KEY (required), GITHUB_TOKEN (optional, read-only public). Put them in Streamlit secrets or environment variables, never in the code."""
import os
import streamlit as st
from google import genai
from google.genai import types
import time
import agent_core as ac

st.set_page_config(page_title='GitHub Repo Reviewer Agent', layout='wide')
MAX_PER_SESSION = 5


def secret(name):
    try: return st.secrets[name]
    except Exception: return os.environ.get(name)


@st.cache_resource
def _cache(): return {}                     # repo -> (time, result); a simple one-hour cache so repeated clicks do not use up the Gemini quota


def review_repo(repo, on_event):
    hit = _cache().get(repo)
    if hit and time.time() - hit[0] < 3600: on_event('Using the result from the last hour for this repo.'); return hit[1]
    ac.configure(secret('GITHUB_TOKEN'))
    client = genai.Client(api_key=secret('GEMINI_API_KEY'), http_options=types.HttpOptions(timeout=45_000))      # 45 s per Gemini call, so the app can never hang
    try: res = ac.run_agent(client, repo, deadline_s=120, on_event=on_event)
    except Exception as e: res = {'repo': repo, 'error': f'{type(e).__name__}: {str(e)[:200]}', 'calls': []}
    if not res.get('error'): _cache()[repo] = (time.time(), res)
    return res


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
        with st.status(f'Agent is exploring {repo} (up to 2 minutes)...', expanded=True) as status:
            res = review_repo(repo, lambda t: status.write(t))
            status.update(label='Done' if not res.get('error') else 'Stopped', state='complete' if not res.get('error') else 'error', expanded=False)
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
