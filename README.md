# GitHub Repo Reviewer Agent

**Live app:** https://reporeview-agent.streamlit.app

Paste a public GitHub repository. An AI agent (Gemini with function calling) explores it with **7 tools**, then writes a short review: what the project does, a **security check for leaked secrets**, how good the README is, what is found or missing (license, tests, CI, dependency file, .gitignore) and the 3 most useful improvements. The app shows **every tool the agent called**.

> A learning project. The review is a helpful second opinion, not a verdict. The checks are pattern-based and can miss things or raise false alarms.

## The 7 tools (plain Python, tested without AI)
| Tool | What it does |
|---|---|
| `get_repo_info` | description, language, license, last push (GitHub API) |
| `list_files`, `read_file`, `get_recent_commits` | explore the repo |
| `check_project_health` | yes/no checks: README, license, tests, CI, dependency file, .gitignore (top level) |
| `check_readme_quality` | README rubric: intro, install, usage, demo/screenshot, results with numbers, limitations, each with the evidence line |
| `scan_for_secrets` | scans up to 40 text files (including notebook outputs) for API keys, tokens, private keys, committed `.env`/secret files and hard-coded passwords. **Returns masked previews only**, never the full value |

## How it works
- **Agent loop** (written by hand, not a framework): Gemini asks for a tool -> our code runs it -> the result goes back to Gemini -> repeat until it answers.
- **Required checks:** if the agent tries to answer before running the four required tools (repo info, health, README rubric, secret scan), it is sent back to finish them. If a check still did not run, the app says so.
- **Safety rules:** it may only state facts seen in tool results; tool output is treated as data, not instructions (protects against instructions hidden in a README); it may only inspect the repo you asked for; it must never write out a secret value (the scanner never gives it the full value in the first place); busy models (503/429) trigger retry and a switch to another model; an expired GitHub token falls back to unauthenticated access; every Gemini call has a time limit; a per-session review limit protects the free API quota.

## Responsible use
The scanner only reads **public** files and shows masked previews. Use it on your own repositories. If you find a real key in someone else's repository, tell the owner and never use it. If a key of yours was exposed: **revoke it first**, then clean the history (deleting the file is not enough).

## Evaluation
_To be filled in with real numbers (about 15 repos, agent vs. Gemini without tools)._

## Limitations
- The scanner checks up to 40 files with known patterns: no finding does not prove a repo is clean, and a "possible" finding may be a false alarm.
- The README rubric is keyword-based: it shows *where* a part is mentioned, not how good it is.
- Tests and CI are looked for at the top level and `.github/workflows` only.
- Public repos only. Free API limits apply.

## Run
```
pip install -r requirements.txt
```
Set `GEMINI_API_KEY` (and optionally `GITHUB_TOKEN`, read-only public) in `.streamlit/secrets.toml` or as environment variables, then:
```
streamlit run app.py
```
**Never commit keys.** `.streamlit/secrets.toml` is in `.gitignore`.
