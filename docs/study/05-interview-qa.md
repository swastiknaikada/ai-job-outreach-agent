# 05 · Interview Q&A Cheat-Sheet

A single sheet collecting the key talking points. Every answer maps to real code.

## Architecture
- **Q: Walk me through the system.**
  A LangGraph agent (`app/graph.py`) runs `scrape → pick → find_email → tailor → write → send`
  in a loop with conditional branches. FastAPI (`app/main.py`) starts a run in a background thread
  and streams each node's events to a 4-panel web UI over SSE. The LLM is swappable
  (`app/llm.py`).

- **Q: What makes it an agent and not a script?**
  Runtime branching on observed state — `route_after_find` skips leads with no verified email,
  `route_after_pick` ends the run when all leads are processed — inside a loop.

## Reliability
- **Q: How does it never get stuck in a loop?**
  `current_index` advances on every lead whether sent or skipped; `find_email_node` advances on
  skip and `route_after_find` is bounds-safe; `route_after_pick` routes to `END` when the index
  passes the last lead.
- **Q: What happens when the LLM call fails?**
  `write_email_node` falls back to a template (`_template`); `tailor_resume_node` falls back to the
  base resume. A single failure marks the lead `failed` and the loop still advances
  (`send_email_node`).

## Safety
- **Q: How do you demo live sending without spamming recruiters?**
  `DEMO_RECIPIENT` in `app/toolkit/email_sender.py` overrides the real `to`, so every send goes to
  your own inbox. Plus a `DAILY_EMAIL_CAP` (default 50).
- **Q: How do you keep secrets out of the repo?**
  `.gitignore` excludes `.env`, `resumes/*`, `output/*`; keys are entered in the browser per
  request; tests inject fakes and never call real services. Task 21 runs a pre-publish secret scan.
- **Q: How do you stop fabricated resume content / guessed emails?**
  See `04-resume-guardrails.md` — summary-only edits + 1-page fallback; verified-source emails only.

## Web layer
- **Q: Why SSE over WebSocket?** One-way server→browser stream of log events; SSE is simpler and
  auto-reconnects. (See `02-fastapi-and-sse.md`.)
- **Q: Why an in-memory event bus?** Single-process, single-user tool; a dict of lists
  (`app/events.py`) is the simplest correct design, with a `threading.Lock` for the worker thread.

## Testing
- **Q: How is it tested without network/LLM/SMTP?** 37 tests, all mock the boundaries: HTTP via
  monkeypatched `httpx.get`, SMTP via a `FakeSMTP`, the LLM via `FakeLLM` in `tests/conftest.py`.
  `tests/test_graph.py` runs the whole graph end-to-end with everything mocked.
