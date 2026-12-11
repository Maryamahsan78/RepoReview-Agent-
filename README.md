# GitHub Repo Reviewer Agent

**Live app: https://reporeview-agent.streamlit.app**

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
Question: when the agent says whether a repository has a README, license, tests, CI workflow, dependency file and .gitignore, is it right, and is that better than Gemini answering **without tools**?

**Setup.** 15 public repositories: 7 of my own and 8 well-known ones. The ground truth comes from a separate, deeper check: the full git file tree (every folder) plus GitHub's license field, not from the agent's own tools. 6 yes/no facts per repository = 90 answers per method. A missing answer counts as wrong.

| | Agent (with tools) | Gemini without tools | Always-guess-the-majority |
|---|---|---|---|
| Overall accuracy (90 answers) | **98.9%** (89/90) | 86.7% (78/90) | 74.4% |
| My 7 repos | 100% | 83.3% | |
| 8 well-known repos | 97.9% | 89.6% | |

Per field, the agent scored 100% on README, license, CI, dependency file and .gitignore, and 93.3% on tests. Difference agent minus no-tools baseline: **+12.2 points** (95% bootstrap range +4.4 to +20.0, resampling repositories).

**The one mistake:** `rasbt/LLMs-from-scratch` has tests in a sub-folder, and the tool only checks the top level. That is a limit of the tool, not an invented fact. On "tests" the agent and the no-tools baseline both scored 93.3%.

**Secret scanner** (tested separately, on synthetic strings only): found 18 of 18 fake secrets with real-looking formats (Google, GitHub, AWS, Hugging Face, private-key block) with 0 false alarms on 12 look-alike lines, and the full value never appears in its output.

**How to read this honestly**
- Small test: 15 repositories. It measures whether the agent reports the file facts correctly, not whether the whole review is good.
- The agent's tools read the same GitHub data as the ground truth, so high accuracy mostly shows that the agent passes tool results on faithfully.
- The baseline did worse on my own (unknown to it) repositories than on famous ones, as expected.
- The scanner was tested on synthetic strings, not on real leaked keys. It is not a security guarantee.

## Limitations
- The scanner checks up to 40 files with known patterns: no finding does not prove a repo is clean, and a "possible" finding may be a false alarm.
- The README rubric is keyword-based: it shows *where* a part is mentioned, not how good it is.
- Tests and CI are looked for at the top level and `.github/workflows` only (this caused the one evaluation mistake: tests inside a sub-folder).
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
