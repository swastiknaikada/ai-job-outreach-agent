"""LinkedIn hiring-post scraper via Apify — the agent's primary EMAIL source.

Searches LinkedIn posts for hiring keywords and extracts the recruiter email
straight from the post body (verified-source-only — no hr@domain guessing).

Ported + scrubbed from job-toolkit/scrapers/linkedin_posts.py. Returns plain
dicts shaped for app.toolkit.scrapers.search_leads():
    {company, title, location, url, description, raw_text, hr_email, hr_name}

Actor: apimaestro/linkedin-posts-search-scraper-no-cookies (override via
LINKEDIN_POSTS_ACTOR). Each query = one actor run = Apify credit, so the query
list is kept short and `total_posts` does the heavy lifting.
"""
import logging
import os

from app.toolkit.apify_pool import get_apify_pool
from app.toolkit.hiring_post_base import (
    extract_emails, extract_phones, guess_role, guess_location, detect_apply_instruction,
)

logger = logging.getLogger("ai-agent.linkedin_posts")

DEFAULT_ACTOR = "apimaestro/linkedin-posts-search-scraper-no-cookies"


def _date_filter(days_back: int) -> str:
    if days_back <= 1:
        return "past-24h"
    if days_back <= 7:
        return "past-week"
    return "past-month"


def _build_queries(skills: str, location: str) -> list[str]:
    """Craft a few LinkedIn search queries from the user's skills + location."""
    loc = (location or "").split(",")[0].strip() or "India"
    terms = [s.strip() for s in (skills or "").split(",") if s.strip()][:3]
    if not terms:
        terms = ["data analyst", "python developer"]
    return [f"hiring {t} {loc} fresher" for t in terms]


def fetch_linkedin_leads(skills: str, location: str, days_back: int = 30,
                         per_query: int = 30, query_index: int = 0) -> list[dict]:
    """Return hiring-post leads with emails pre-extracted from the post body.

    `query_index` lets the rescrape loop ask for a *different* query on later
    rounds (pagination across the query list) instead of repeating round 1.
    """
    pool = get_apify_pool()
    if not pool.available:
        logger.warning("LinkedIn posts: no Apify tokens available — skipping")
        return []

    actor_id = os.getenv("LINKEDIN_POSTS_ACTOR", DEFAULT_ACTOR)
    queries = _build_queries(skills, location)
    # On round 0 run all queries; on later rounds run one fresh query per round.
    if query_index > 0:
        queries = [queries[query_index % len(queries)]]

    search_terms = [s.strip() for s in (skills or "").split(",") if s.strip()]
    locations = [l.strip() for l in (location or "").split(",") if l.strip()]
    seen_urls: set[str] = set()
    out: list[dict] = []

    for q in queries:
        if not pool.available:
            logger.warning("LinkedIn posts: all Apify tokens exhausted, stopping")
            break
        run_input = {
            "keyword": q,
            "sort_type": "date_posted",
            "date_filter": _date_filter(days_back),
            "total_posts": int(os.getenv("LINKEDIN_POSTS_MAX", str(per_query))),
        }
        try:
            run = pool.run_actor(actor_id, run_input)
            if run is None:
                continue
            # apify-client v3 returns a Run model object, not a dict
            dataset_id = run.default_dataset_id if hasattr(run, "default_dataset_id") else run.get("defaultDatasetId")
            items = pool.get_dataset_items(dataset_id)
            logger.info("LinkedIn [%s]: %s raw items", q[:50], len(items))
        except Exception as e:
            logger.warning("LinkedIn posts [%s]: actor failed — %s", q[:50], e)
            continue

        for item in items:
            url = item.get("post_url") or item.get("postUrl") or item.get("url", "")
            text = item.get("text") or item.get("postText") or item.get("content", "")
            if not isinstance(text, str):
                text = str(text) if text else ""
            if not isinstance(url, str) or not url or url in seen_urls or not text:
                continue
            seen_urls.add(url)

            emails = extract_emails(text)
            phones = extract_phones(text)
            instruction = detect_apply_instruction(text)
            # Only keep posts with a real contact channel.
            if not emails and not phones and not instruction:
                continue

            author_obj = item.get("author") or {}
            author = author_obj.get("name", "") if isinstance(author_obj, dict) else ""
            headline = author_obj.get("headline", "") if isinstance(author_obj, dict) else ""

            out.append({
                "company": headline or author or "LinkedIn post",
                "title": guess_role(text, search_terms) or "Open role",
                "location": guess_location(text, locations),
                "url": url,
                "description": text[:1500],
                "raw_text": text,                      # full text — find_email regex needs it
                "hr_email": emails[0] if emails else "",
                "hr_name": author,
            })

    logger.info("LinkedIn posts: %s leads with contacts", len(out))
    return out
