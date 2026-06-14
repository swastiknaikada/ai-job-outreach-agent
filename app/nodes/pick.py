"""Node: pick_next_lead — loop controller. 3-way route: done / continue / rescrape.

route_after_pick now checks three conditions in order:
  1. Target hit (sent >= target) → "done"
  2. More leads in current pool → "continue"
  3. Pool exhausted but sources still fresh → "rescrape"
  4. Nothing left → "done"
"""
from app.config import MAX_SCRAPE_ROUNDS
from app import events


def pick_next_lead(state: dict) -> dict:
    rid = state.get("run_id", "")
    idx = state["current_index"]
    leads = state["leads"]
    if idx >= len(leads):
        events.emit(rid, {"node": "pick", "status": "done", "message": "All leads processed"})
        return {**state, "done": True}
    lead = leads[idx]
    events.emit(rid, {"node": "pick", "status": "running",
                      "message": f"Lead {idx+1}/{len(leads)}: {lead.company} — {lead.title}"})
    return {**state, "done": False}


def route_after_pick(state: dict) -> str:
    target = state.get("target_emails", 5)
    if state.get("sent_count", 0) >= target:
        return "done"
    pool_exhausted = state.get("done") or state["current_index"] >= len(state["leads"])
    if pool_exhausted:
        exhausted = state.get("sources_exhausted", False)
        scrape_round = state.get("scrape_round", 0)
        if not exhausted and scrape_round < MAX_SCRAPE_ROUNDS:
            return "rescrape"
        return "done"
    return "continue"
