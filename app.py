"""GitHub Repo Reviewer Agent v2 (Streamlit). Run: streamlit run app.py
Secrets needed: GEMINI_API_KEY (required), GITHUB_TOKEN (optional, read-only public). Put them in Streamlit secrets or environment variables, never in the code."""
import os, time
import streamlit as st
from google import genai
from google.genai import types
import agent_core as ac

st.set_page_config(page_title='GitHub Repo Reviewer Agent', layout='wide')
MAX_PER_SESSION = 5
CACHE_VERSION = 'v2.0'                      # change this when the agent changes, so old cached results are never shown
LABELS = {'has_readme': 'README', 'has_license': 'License', 'has_tests': 'Tests', 'has_ci_workflow': 'CI workflow', 'has_dependency_file': 'Dependency file', 'has_gitignore': '.gitignore',
          'secrets_found': 'Secrets found', 'readme_has_install': 'README: install steps', 'readme_has_usage': 'README: how to run', 'readme_has_demo': 'README: demo / screenshot',
          'readme_has_results': 'README: results', 'readme_has_limitations': 'README: limitations'}


def secret(name):
    try: return st.secrets[name]
    except Exception: return os.environ.get(name)


@st.cache_resource
def _cache(): return {}                     # repo -> (time, result); a simple one-hour cache so repeated clicks do not use up the Gemini quota


def review_repo(repo, on_event):
    key = (CACHE_VERSION, repo); hit = _cache().get(key)
    if hit and time.time() - hit[0] < 3600: on_event('Using the result from the last hour for this repo.'); return hit[1]
    ac.configure(secret('GITHUB_TOKEN'))
    client = genai.Client(api_key=secret('GEMINI_API_KEY'), http_options=types.HttpOptions(timeout=45_000))      # 45 s per Gemini call, so the app can never hang
    try: res = ac.run_agent(client, repo, on_event=on_event)
    except Exception as e: res = {'repo': repo, 'error': f'{type(e).__name__}: {str(e)[:200]}', 'calls': []}
    if not res.get('error'): _cache()[key] = (time.time(), res)
    return res


def fact_label(key, v):
    if v is None: return 'Not checked'
    if key == 'secrets_found': return 'YES: see the security section' if v else 'None found'
    return 'Found' if v else 'Not found'


st.title('GitHub Repo Reviewer Agent')
st.caption('Paste a **public** repository. An AI agent explores it with 7 tools (README, files, commits, health checks, a README rubric and a **secret scanner**) and writes a short review. It may only state what it saw through a tool, and you can see every tool it called. A learning project; the review is a helpful second opinion, not a verdict.')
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
        with st.status(f'Agent is exploring {repo} (up to 2.5 minutes)...', expanded=True) as status:
            res = review_repo(repo, lambda t: status.write(t))
            status.update(label='Done' if not res.get('error') else 'Stopped', state='complete' if not res.get('error') else 'error', expanded=False)
        st.session_state['used'] += 1; st.session_state['result'] = res

res = st.session_state.get('result')
if res:
    if res.get('error'): st.error(res['error'])
    out = res.get('outputs') or {}
    if res.get('review'):
        st.subheader(f"Review: {res['repo']}")
        scan = out.get('scan_for_secrets')
        if scan is None: st.warning('Security: the secret scan did not run, so nothing can be said about leaked keys.')
        elif scan['findings'] or scan['secret_files_committed']:
            st.error('Possible leaked secrets found. If any of these is a real key, **revoke or rotate it now** and remove it from the git history (deleting the file is not enough).')
            if scan['secret_files_committed']: st.write('Secret-type files committed: ' + ', '.join(f'`{f}`' for f in scan['secret_files_committed']))
            if scan['findings']: st.table([{'file': f['file'], 'line': f['line'], 'type': f['type'], 'confidence': f['confidence'], 'preview (masked)': f['masked_preview']} for f in scan['findings']])
        else:
            st.success(f"No secrets found in {scan['files_scanned']} scanned files (of {scan['text_files_total']} text files). This does not prove there are none.")
        if scan is not None: st.caption('The scanner shows masked previews only. If you find a real key in someone else\'s repository, tell the owner; never use it.')
        if res.get('skipped_checks'): st.warning('The agent did not complete these required checks: ' + ', '.join(res['skipped_checks']) + '. Treat the review as incomplete.')
        left, right = st.columns([3, 2])
        with left: st.markdown(res['review'])
        with right:
            st.subheader('Checklist the agent reported')
            st.table({LABELS[k]: fact_label(k, v) for k, v in res['facts'].items()})
            st.caption('"Not found" means not found at the top level (or .github/workflows), not proof that it does not exist.')
            rq = out.get('check_readme_quality')
            if rq and rq.get('has_readme'):
                with st.expander('README rubric (checked by code, with the evidence line)'):
                    for k in ['install', 'usage', 'demo', 'results', 'limitations']:
                        ev = (rq.get('evidence') or {}).get(k); st.write(('✅ ' if rq.get('has_' + k) else '❌ ') + k.capitalize() + (f': `{ev}`' if ev else ''))
                    st.caption(rq.get('note', ''))
    if res.get('calls'):
        with st.expander(f"Tools the agent called ({len(res['calls'])})", expanded=False):
            for n, c in enumerate(res['calls'], 1): st.write(f"{n}. `{c['tool']}` {c['args']} " + ('' if c['ok'] else f"-> error: {c['error']}"))
            if res.get('nudges'): st.caption(f"The agent tried to answer early {res['nudges']} time(s) and was sent back to finish the required checks.")
            if res.get('model'): st.caption(f"Model: {res['model']}")
