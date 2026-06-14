"""Node: pick_next_lead — loop controller. Decides done vs continue."""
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
    """Conditional edge: 'done' ends the graph, 'continue' proceeds to find_email."""
    return "done" if state.get("done") or state["current_index"] >= len(state["leads"]) else "continue"
