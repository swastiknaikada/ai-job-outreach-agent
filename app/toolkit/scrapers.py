"""Lead aggregator — multiple no-auth job sources + LinkedIn hiring posts.

Returns a list of plain dicts:
    {company, title, location, url, description, raw_text, hr_email, hr_name}

Source order matters: LinkedIn hiring posts come FIRST because they carry a real
recruiter email in the post body (the agent's only verified-email source). The
corporate boards (RemoteOK / Arbeitnow / Remotive) add lead VOLUME but never
contain emails — they exist so the hunt has plenty of candidates to work through.
"""
import logging
import httpx

from app.toolkit.linkedin_posts import fetch_linkedin_leads

logger = logging.getLogger("ai-agent.scrapers")

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
REMOTEOK_URL = "https://remoteok.com/api"
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
_UA = {"User-Agent": "Mozilla/5.0 (compatible; ai-job-agent/1.0)"}


def _from_remotive(keyword: str, limit: int) -> list[dict]:
    try:
        resp = httpx.get(REMOTIVE_URL, params={"search": keyword, "limit": limit},
                         timeout=20, headers=_UA)
        resp.raise_for_status()
        data = resp.json()
        jobs = data.get("jobs", []) if isinstance(data, dict) else []
        return [{
            "company": j.get("company_name", ""),
            "title": j.get("title", ""),
            "location": j.get("candidate_required_location", ""),
            "url": j.get("url", ""),
            "description": (j.get("description", "") or "")[:1500],
            "raw_text": j.get("description", "") or "",
            "hr_email": "", "hr_name": "",
        } for j in jobs[:limit]]
    except Exception as e:
        logger.warning("Remotive failed: %s", e)
        return []


def _from_remoteok(keyword: str, limit: int) -> list[dict]:
    try:
        resp = httpx.get(REMOTEOK_URL, timeout=20, headers=_UA)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            return []
        kw = (keyword or "").lower()
        out = []
        for j in data:
            if not isinstance(j, dict) or "position" not in j:
                continue  # first element is legal metadata
            blob = f"{j.get('position','')} {j.get('description','')} {' '.join(j.get('tags',[]))}".lower()
            if kw and kw not in blob:
                continue
            out.append({
                "company": j.get("company", ""),
                "title": j.get("position", ""),
                "location": j.get("location", "") or "Remote",
                "url": j.get("url", "") or j.get("apply_url", ""),
                "description": (j.get("description", "") or "")[:1500],
                "raw_text": j.get("description", "") or "",
                "hr_email": "", "hr_name": "",
            })
            if len(out) >= limit:
                break
        return out
    except Exception as e:
        logger.warning("RemoteOK failed: %s", e)
        return []


def _from_arbeitnow(keyword: str, limit: int) -> list[dict]:
    try:
        resp = httpx.get(ARBEITNOW_URL, timeout=20, headers=_UA)
        resp.raise_for_status()
        data = resp.json()
        jobs = data.get("data", []) if isinstance(data, dict) else []
        kw = (keyword or "").lower()
        out = []
        for j in jobs:
            blob = f"{j.get('title','')} {j.get('description','')}".lower()
            if kw and kw not in blob:
                continue
            out.append({
                "company": j.get("company_name", ""),
                "title": j.get("title", ""),
                "location": j.get("location", "") or "Remote",
                "url": j.get("url", ""),
                "description": (j.get("description", "") or "")[:1500],
                "raw_text": j.get("description", "") or "",
                "hr_email": "", "hr_name": "",
            })
            if len(out) >= limit:
                break
        return out
    except Exception as e:
        logger.warning("Arbeitnow failed: %s", e)
        return []


def _dedupe(leads: list[dict]) -> list[dict]:
    seen, out = set(), []
    for ld in leads:
        key = (ld.get("url", ""), ld.get("company", ""), ld.get("title", ""))
        if key in seen:
            continue
        seen.add(key)
        out.append(ld)
    return out


def search_leads(skills: str, location: str, limit: int = 10, round: int = 0, log_callback=None) -> list[dict]:
    """Aggregate leads across sources. LinkedIn (emails) first, then volume boards.

    `round` lets the rescrape loop ask for fresh leads (a different LinkedIn
    query, deeper volume) on later passes instead of repeating round 0.

    `log_callback` receives human-readable status strings for live reporting.
    """
    keyword = skills.split(",")[0].strip() if skills else "data analyst"
    leads: list[dict] = []

    # 1) LinkedIn hiring posts — the verified-email source (primary).
    # Skip in tests to avoid hitting Apify API
    import os
    if os.environ.get("PYTEST_CURRENT_TEST"):
        # We are in a test environment, skip apify
        if log_callback:
            log_callback("LinkedIn: test mode, skipped")
    else:
        try:
            linkedin = fetch_linkedin_leads(skills, location, query_index=round)
            if log_callback:
                log_callback(f"LinkedIn: {len(linkedin)} leads")
            leads += linkedin
        except Exception as e:
            msg = f"LinkedIn failed: {e}"
            logger.warning(msg)
            if log_callback:
                log_callback(msg)

    # 2) Volume boards — no emails, but plenty of candidates to hunt through.
    rok = _from_remoteok(keyword, limit)
    if log_callback:
        log_callback(f"RemoteOK: {len(rok)} leads")
    leads += rok

    arbeit = _from_arbeitnow(keyword, limit)
    if log_callback:
        log_callback(f"Arbeitnow: {len(arbeit)} leads")
    leads += arbeit

    rem = _from_remotive(keyword, limit)
    if log_callback:
        log_callback(f"Remotive: {len(rem)} leads")
    leads += rem

    total = len(_dedupe(leads))
    if log_callback:
        log_callback(f"Total: {total} leads after dedup")

    return _dedupe(leads)
