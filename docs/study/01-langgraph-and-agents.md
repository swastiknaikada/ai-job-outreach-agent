# 01 · LangGraph & What Makes This an Agent

## What it is
LangGraph models work as a **stateful graph**: nodes are functions that take state and return
updated state; edges (some conditional) decide what runs next. Our graph lives in
`app/graph.py` → `build_graph()`.

## Why we chose it
A plain script runs top-to-bottom. An **agent** loops, branches on what it observes, and decides
the next step at runtime. Our graph does exactly that: it scrapes leads, then loops over them,
**branching** — skip a lead with no verified email, or proceed to tailor → write → send.

## Where it lives in code
- `app/state.py` — `AgentState` (TypedDict that flows through nodes) + `Lead` dataclass.
- `app/nodes/*.py` — one function per node: `scrape_leads`, `pick_next_lead`,
  `find_email_node`, `tailor_resume_node`, `write_email_node`, `send_email_node`.
- `app/graph.py` — wires nodes + conditional edges:
  - `pick` → `route_after_pick` → `{done: END, continue: find_email}`
  - `find_email` → `route_after_find` → `{skip: pick, proceed: tailor}`
  - linear: `tailor → write → send → pick` (loop back).

## The loop-safety detail (interview gold)
A naive skip edge (`find_email → pick` without advancing the index) would re-pick the same lead
forever. Fix in `app/nodes/find_email.py`: on skip we return
`{**state, "current_index": idx + 1}`, and `route_after_find` is **bounds-safe** (checks
`idx < len(leads)` before reading `leads[idx].hr_email`). So the loop always terminates.

## One-sentence explanation
"It's a LangGraph state machine that loops over leads and conditionally branches — skip,
or tailor-write-send — which is what makes it an agent, not a script."

## Likely questions
- **Q: What makes this an agent vs a script?** It observes state (does this lead have an email?)
  and chooses the next node at runtime via conditional edges, in a loop.
- **Q: How do you prevent infinite loops?** Index advances on every lead (sent or skipped), and
  `route_after_pick` ends the graph once `current_index >= len(leads)`. Also a `recursion_limit`.
- **Q: Why a TypedDict for state?** LangGraph passes one state object node-to-node; a typed dict
  documents the shape and keeps node returns consistent.
