"""Minimal no-auth job scrapers, copied + scrubbed from job-toolkit.

Returns a list of plain dicts: {company, title, location, url, description, raw_text}.
"""
import logging
import httpx

logger = logging.getLogger("ai-agent.scrapers")

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"


def _from_remotive(keyword: str, limit: int) -> list[dict]:
    try:
        resp = httpx.get(REMOTIVE_URL, params={"search": keyword, "limit": limit}, timeout=20)
        resp.raise_for_status()
        out = []
        for j in resp.json().get("jobs", [])[:limit]:
            out.append({
                "company": j.get("company_name", ""),
                "title": j.get("title", ""),
                "location": j.get("candidate_required_location", ""),
                "url": j.get("url", ""),
                "description": (j.get("description", "") or "")[:1500],
                "raw_text": j.get("description", "") or "",
            })
        return out
    except Exception as e:
        logger.warning("Remotive failed: %s", e)
        return []


def search_leads(skills: str, location: str, limit: int = 10) -> list[dict]:
    """Search by the first keyword in `skills`. Returns plain dicts."""
    keyword = skills.split(",")[0].strip() if skills else "data analyst"
    leads = _from_remotive(keyword, limit)
    return leads
