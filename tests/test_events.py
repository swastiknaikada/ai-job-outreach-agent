# tests/test_events.py
from app import events


def test_emit_and_drain():
    events.reset("run1")
    events.emit("run1", {"node": "scrape", "message": "found 3"})
    events.emit("run1", {"node": "send", "message": "sent"})
    drained = events.drain("run1")
    assert len(drained) == 2
    assert drained[0]["node"] == "scrape"


def test_drain_is_empty_after():
    events.reset("run2")
    events.emit("run2", {"node": "x"})
    events.drain("run2")
    assert events.drain("run2") == []
