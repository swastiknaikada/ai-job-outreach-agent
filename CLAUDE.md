# AI Job-Outreach Agent — CLAUDE.md

## Purpose
A self-contained, autonomous AI job-outreach agent. It finds hiring leads, picks + lightly
tailors a resume, writes a personalized cold email, sends it, and streams its reasoning live to a
web UI. Publishable as a public GitHub repo with **no secrets**.

## Architecture
```
scrape → pick → find_email → (skip if no email) → tailor → write → send → loop → END
```
- **Graph (LangGraph):** `app/graph.py` `build_graph()` — nodes + conditional edges.
- **State:** `app/state.py` — `AgentState` TypedDict + `Lead` dataclass.
- **LLM (swappable):** `app/llm.py` `get_llm(provider, api_key, model)` — opencode (default,
  DeepSeek V4 Flash Free) / gemini / anthropic.
- **Web:** `app/main.py` FastAPI — `/hunt` runs the graph in a background thread, `/stream/{id}`
  streams node events over SSE to `frontend/index.html` (4 panels).
- **Toolkit (copied + scrubbed):** `app/toolkit/scrapers.py` (Remotive, no-auth),
  `email_finder.py` (verified-source only — no `hr@` guessing), `email_sender.py` (Gmail SMTP +
  DEMO_RECIPIENT override + daily cap).

## Key decisions (from spec §2)
1. **LangGraph over a script** — runtime branching + loop = a real agent. (`route_after_pick`,
   `route_after_find`.)
2. **Swappable LLM** — user brings their own key; OpenCode is OpenAI-compatible so `ChatOpenAI`
   works against its base_url.
3. **SSE not WebSocket** — one-way server→browser log stream; simpler, auto-reconnect.
4. **In-memory event bus** (`app/events.py`) — single-process/single-user tool; dict-of-lists +
   lock.
5. **Resume guardrails** — summary-line edit only, never fabricate experience, validate 1 page,
   fall back to base. (`app/resume_tailor.py`.)
6. **Verified emails only** — post-text regex + optional Hunter.io; no pattern guessing.
7. **Safe demos** — `DEMO_RECIPIENT` reroutes all sends to your own inbox; `DAILY_EMAIL_CAP`.
8. **Loop safety** — index advances on send AND skip; `route_after_find` is bounds-safe → no
   infinite loop.

## File map
`app/{config,llm,state,graph,events,resume_tailor,main}.py` ·
`app/nodes/{scrape,pick,find_email,tailor,write,send}.py` ·
`app/toolkit/{scrapers,email_finder,email_sender}.py` · `frontend/index.html` ·
`tests/test_*.py` (37 tests) · `docs/study/01-05*.md` · `README.md`.

## What's built vs pending
- **Built (Tasks 0–20):** full scaffold, config, LLM, state, all 3 toolkit modules, resume
  tailoring, event bus, all 6 nodes, the graph, FastAPI (health/index/resumes/hunt/stream/send),
  frontend, README, 5 study docs. **`python -m pytest` → 37 passing.**
- **Pending (Task 21):** GitHub publish only. CLAUDE.md (this file) is done; local secret scan
  done. Remaining: `gh repo create ai-job-outreach-agent --public --source . --remote origin
  --push` (run after `gh auth login`). Verify `.env`, `resumes/*`, `output/*` are NOT in
  `git ls-files` before pushing.

## How to resume
1. `cd ai-agent`. Tests run via the Windows venv: `./.venv/Scripts/python.exe -m pytest`.
2. Confirm green, then do the Task 21 GitHub push above.
3. Copy `.env.example` → `.env` and fill real keys to run live (`uvicorn app.main:app --reload`).
