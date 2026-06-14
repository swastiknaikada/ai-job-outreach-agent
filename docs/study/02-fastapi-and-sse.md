# 02 · FastAPI & Server-Sent Events (SSE)

## What it is
FastAPI is the web layer (`app/main.py`). SSE is a one-way stream from server to browser over a
single long-lived HTTP response — perfect for "push the agent's live reasoning to the UI."

## Why SSE, not WebSocket
The data flows **one direction** (server → browser). SSE is simpler (plain HTTP, auto-reconnect,
no handshake protocol) and exactly fits a live log. WebSocket is bidirectional and heavier than
we need.

## Where it lives in code
- `app/main.py`:
  - `POST /hunt` — creates an 8-char `run_id`, resets its event queue, launches the graph in a
    worker thread (`run_in_executor` → `_run_graph_bg`), returns `{run_id}` immediately.
  - `GET /stream/{run_id}` — `EventSourceResponse` that polls `events.drain(run_id)` every 0.4s
    and yields each event as JSON until it sees the `end` event.
  - `POST /resumes` — saves uploaded resume files to `RESUMES_DIR`.
  - `POST /send` — manual single send (mailbox panel).
  - `GET /` — serves `frontend/index.html`; `GET /health` — liveness.
- `app/events.py` — the in-memory bus (see doc 05's note on simplicity).

## The flow
1. Browser POSTs `/hunt` → gets `run_id`.
2. Browser opens `EventSource("/stream/<run_id>")`.
3. The background graph thread calls `events.emit(run_id, {...})` from each node.
4. The stream generator drains and forwards those events; the browser appends them live.

## One-sentence explanation
"`/hunt` starts the graph in a background thread and returns a run_id; the browser subscribes to
`/stream/<run_id>` over SSE and watches the agent's events appear in real time."

## Likely questions
- **Q: Why run the graph in a thread?** So `/hunt` returns instantly and the SSE stream can start
  before the (slow, network + LLM) graph finishes.
- **Q: Why poll the queue every 0.4s instead of pushing?** Single-process, single-user tool — a
  drained in-memory list is the simplest correct design. (Trade-off acknowledged.)
- **Q: How does the stream know when to stop?** The `finally` in `_run_graph_bg` emits an `end`
  event; the generator sets `ended=True` and the browser calls `es.close()`.
