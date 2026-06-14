"""HR email discovery — verified sources only (post-text regex + optional Hunter.io).

No pattern guessing (hr@company.com) — the spec forbids it (~0% reply rate).
"""
import os
import re
import logging
import httpx

logger = logging.getLogger("ai-agent.email_finder")

HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "").strip()
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def extract_email_from_text(text: str) -> str | None:
    if not text:
        return None
    m = EMAIL_RE.search(text)
    return m.group(0) if m else None


def _hunter_lookup(domain: str) -> str | None:
    if not HUNTER_API_KEY or not domain:
        return None
    try:
        r = httpx.get("https://api.hunter.io/v2/domain-search",
                      params={"domain": domain, "api_key": HUNTER_API_KEY}, timeout=20)
        r.raise_for_status()
        emails = r.json().get("data", {}).get("emails", [])
        return emails[0]["value"] if emails else None
    except Exception as e:
        logger.warning("Hunter lookup failed: %s", e)
        return None


def find_email(company: str = "", raw_text: str = "", domain: str = "") -> str | None:
    """Return a verified HR email or None. Post text first, then Hunter.io."""
    return extract_email_from_text(raw_text) or _hunter_lookup(domain)
