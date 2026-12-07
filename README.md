# GitHub Repo Reviewer Agent

Paste a public GitHub repository. An AI agent (Gemini with function calling) explores it with five tools, then writes a short review: what the project does, what is found or missing (README, license, tests, CI, dependency file, .gitignore) and the 3 most useful improvements. The app shows **every tool the agent called**.

> A learning project. The review is a helpful second opinion, not a verdict. The agent only checks the top level of a repo for tests/CI, so "not found" means "not found there".

## How it works
- **Tools** (plain Python, tested without AI): `get_repo_info`, `list_files`, `read_file`, `get_recent_commits`, `check_project_health` (GitHub REST API).
- **Agent loop** (written by hand, not a framework): Gemini asks for a tool -> our code runs it -> the result goes back to Gemini -> repeat until it answers (max 8 steps).
- **Safety rules:** it may only state facts seen in tool results; tool output is treated as data, not instructions (protects against instructions hidden in a README); it may only inspect the repo you asked for; unknown tools and bad arguments return errors instead of crashing; busy models (503/429) trigger retry and a switch to another model; an expired GitHub token falls back to unauthenticated access; per-session review limit protects the free API quota.

## Evaluation
_To be filled in with real numbers from the Step 3 notebook (about 15 repos, yes/no facts checked against code, agent vs. Gemini without tools)._

## Limitations
- Small test; yes/no facts only (whether a repo is "good" is opinion and is not measured).
- Tests/CI are looked for at the top level and `.github/workflows` only.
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
