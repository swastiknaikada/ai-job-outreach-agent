# AI Job-Outreach Agent

An autonomous AI agent that finds hiring leads, tailors your resume, writes personalized
cold emails, and sends them — streaming its reasoning live to a web UI. Built with
**LangGraph** (stateful agent graph), **FastAPI** + **SSE**, and a **swappable LLM provider**
(OpenCode / Gemini / Anthropic).

## Architecture
`scrape → pick → find_email → (skip if none) → tailor_resume → write_email → send → loop`

See `docs/study/` notes for a full explanation.

## Setup
1. `python -m venv .venv && .venv\Scripts\activate` (Windows) or `source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. Copy `.env.example` → `.env` and fill in **your own** keys:
   - `OPENCODE_ZEN_API_KEY` — from https://opencode.ai/auth
   - `GMAIL_ADDRESS` + `GMAIL_APP_PASSWORD` — https://myaccount.google.com/apppasswords
   - (optional) `DEMO_RECIPIENT` — route all sends to your own inbox for safe demos
4. Put 2–5 resumes (`.html` or `.pdf`) in `resumes/`
5. `uvicorn app.main:app --reload` → open http://127.0.0.1:8000

## Safety
- No keys, resumes, or personal data are committed (`.gitignore`).
- Set `DEMO_RECIPIENT` to demo live sending without emailing real recruiters.
- Daily send cap (default 50) via `DAILY_EMAIL_CAP`.
- HR emails come only from verified sources (post-text regex + optional Hunter.io) — no `hr@company.com` guessing.

## Tests
`python -m pytest`
