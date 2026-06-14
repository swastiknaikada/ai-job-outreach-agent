"""Persistent record of who we've already emailed — survives across sessions.

The in-run dedupe (`state['sent_emails']`) only stops a duplicate *within one
hunt*. It resets to [] every new run, so without this a fresh session re-emails
the same lead it already contacted yesterday. This module is the durable layer:
every real send is appended to output/sent_registry.json, and a new hunt seeds
its dedupe set from here.

Demo sends (DEMO_RECIPIENT rerouted to your own inbox) are recorded with
mode="demo" but never block future sends — only real ("live") sends do.
"""
import json
import logging
from datetime import date
from pathlib import Path

logger = logging.getLogger("ai-agent.sent_registry")

REGISTRY_PATH = Path(__file__).resolve().parent.parent.parent / "output" / "sent_registry.json"


def _norm_email(email: str) -> str:
    """Lowercase + strip so 'HR@Acme.com ' and 'hr@acme.com' match."""
    return (email or "").strip().lower()


def _load() -> list:
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def record_sent(email, company="", url="", subject="", mode="live") -> None:
    """Append one send to the persistent registry. Best-effort; never raises."""
    if not email:
        return
    try:
        entries = _load()
        entries.append({
            "email": _norm_email(email),
            "company": company or "",
            "url": url or "",
            "subject": subject or "",
            "mode": mode,
            "date": date.today().isoformat(),
        })
        REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
        REGISTRY_PATH.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    except Exception as e:
        logger.warning("Could not write sent registry: %s", e)


def load_contacted_emails(live_only=True) -> set:
    """Set of normalized emails we've already contacted. live_only ignores demos."""
    out = set()
    for e in _load():
        if live_only and e.get("mode") != "live":
            continue
        addr = _norm_email(e.get("email", ""))
        if addr:
            out.add(addr)
    return out


def load_contacted_urls(live_only=True) -> set:
    """Set of lead URLs we've already contacted — second-line dedupe by post."""
    out = set()
    for e in _load():
        if live_only and e.get("mode") != "live":
            continue
        u = (e.get("url") or "").strip()
        if u:
            out.add(u)
    return out


def filter_uncontacted(leads, live=True):
    """Drop leads already contacted (by email OR url) in a past session.

    Returns (kept_leads, dropped_count). When live is False (demo mode) nothing
    is dropped — demos are for testing and shouldn't be silenced by history.
    """
    if not live:
        return list(leads), 0
    emails = load_contacted_emails(live_only=True)
    urls = load_contacted_urls(live_only=True)
    if not emails and not urls:
        return list(leads), 0
    kept = []
    dropped = 0
    for l in leads:
        email = _norm_email(getattr(l, "hr_email", "") or "")
        url = (getattr(l, "url", "") or "").strip()
        if (email and email in emails) or (url and url in urls):
            dropped += 1
            continue
        kept.append(l)
    return kept, dropped
