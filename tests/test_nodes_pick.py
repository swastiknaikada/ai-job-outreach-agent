"""Node: pick_next_lead — 3-way route controller."""
from app.nodes import pick
from app.state import new_state, Lead


def _state_with(n, idx=0, sent=0, exhausted=False):
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rp", target_emails=5)
    s["leads"] = [Lead(company=f"C{i}", title="DA") for i in range(n)]
    s["current_index"] = idx
    s["sent_count"] = sent
    s["sources_exhausted"] = exhausted
    return s


def test_router_done_when_leads_exhausted_and_sources_dry():
    s = _state_with(2, idx=2, exhausted=True)
    assert pick.route_after_pick(s) == "done"


def test_router_continue_when_leads_remain():
    s = _state_with(2, idx=0)
    assert pick.route_after_pick(s) == "continue"


def test_router_rescrape_when_pool_empty_but_sources_alive():
    s = _state_with(2, idx=2, exhausted=False)
    assert pick.route_after_pick(s) == "rescrape"


def test_router_done_when_target_hit():
    s = _state_with(2, idx=0, sent=5)
    assert pick.route_after_pick(s) == "done"


def test_pick_marks_done_at_end():
    s = _state_with(1, idx=1)
    out = pick.pick_next_lead(s)
    assert out["done"] is True
