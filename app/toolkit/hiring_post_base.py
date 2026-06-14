"""Shared helpers for hiring-post scraping — verified-contact extraction.

Ported + scrubbed from job-toolkit/scrapers/hiring_post_base.py. Pure stdlib.

A hiring post = a public message (LinkedIn etc.) where someone says "we're
hiring" and includes a real contact (email/phone) in the post body. These are
high-signal — the opposite of blind hr@company.com guesses the agent forbids.
"""
import re

# Robust email regex — handles common cases without false-positive trailing dots.
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?\.[a-zA-Z]{2,}")

# India phone formats: +91-XXXXXXXXXX, 91XXXXXXXXXX, 10-digit starting 6/7/8/9.
PHONE_RE = re.compile(r"(?:\+?91[\s\-]?)?[6-9]\d{9}\b|\b\d{5}[\s\-]?\d{5}\b")

APPLY_INSTRUCTION_PATTERNS = [
    (re.compile(r"\bDM\s*me\b", re.I), "DM me"),
    (re.compile(r"\bcomment\s+(?:['\"]?interested['\"]?|below|here)", re.I), "comment to apply"),
    (re.compile(r"\bsend\s+(?:your\s+)?(?:resume|CV)\s+(?:to|at)", re.I), "send resume to email"),
    (re.compile(r"\bshare\s+(?:your\s+)?(?:resume|CV)\s+(?:to|at)", re.I), "share resume to email"),
    (re.compile(r"\bmail\s+(?:me\s+)?at\b", re.I), "email contact provided"),
    (re.compile(r"\bapply\s+(?:at|via|through|here)\b", re.I), "external apply link"),
    (re.compile(r"\bdrop\s+(?:your\s+)?(?:resume|CV)\b", re.I), "drop resume"),
    (re.compile(r"\bwalk[-\s]?in\b", re.I), "walk-in drive"),
]


def extract_emails(text: str) -> list[str]:
    """Pull all valid-looking emails from text. Deduplicated, lowercased."""
    if not text:
        return []
    seen, out = set(), []
    for match in EMAIL_RE.findall(text):
        em = match.lower().rstrip(".,;:")
        if em in seen or em.endswith(".png") or em.endswith(".jpg"):
            continue
        seen.add(em)
        out.append(em)
    return out


def extract_phones(text: str) -> list[str]:
    """Pull India-format phone numbers from text. Deduplicated."""
    if not text:
        return []
    seen, out = set(), []
    for match in PHONE_RE.findall(text):
        normalized = re.sub(r"[\s\-]", "", match)
        if normalized in seen:
            continue
        seen.add(normalized)
        out.append(match.strip())
    return out


def guess_role(text: str, search_terms: list[str]) -> str:
    """Return the first search term that appears in the text (case-insensitive)."""
    if not text:
        return ""
    lo = text.lower()
    for term in search_terms:
        if term.lower() in lo:
            return term
    return ""


def guess_location(text: str, locations: list[str]) -> str:
    """Return the first location keyword that appears in the text."""
    if not text:
        return ""
    lo = text.lower()
    for loc in locations:
        if loc.lower() in lo:
            return loc
    return ""


def detect_apply_instruction(text: str) -> str:
    """Return a short label describing how the post says to apply."""
    if not text:
        return ""
    for pattern, label in APPLY_INSTRUCTION_PATTERNS:
        if pattern.search(text):
            return label
    return ""


def is_hiring_post(text: str, keywords: list[str]) -> bool:
    """Cheap keyword filter — does the text look like a hiring post?"""
    if not text:
        return False
    lo = text.lower()
    return any(kw.lower() in lo for kw in keywords)
