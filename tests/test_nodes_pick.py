# tests/test_nodes_pick.py
from app.nodes import pick
from app.state import new_state, Lead


def _state_with(n, idx=0):
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rp")
    s["leads"] = [Lead(company=f"C{i}", title="DA") for i in range(n)]
    s["current_index"] = idx
    return s


def test_router_done_when_no_leads_left():
    s = _state_with(2, idx=2)
    assert pick.route_after_pick(s) == "done"


def test_router_continue_when_leads_remain():
    s = _state_with(2, idx=0)
    assert pick.route_after_pick(s) == "continue"


def test_pick_marks_done_at_end():
    s = _state_with(1, idx=1)
    out = pick.pick_next_lead(s)
    assert out["done"] is True
