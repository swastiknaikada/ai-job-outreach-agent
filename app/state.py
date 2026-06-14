"""Graph state: the object that flows through every node."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, TypedDict


@dataclass
class Lead:
    company: str
    title: str
    location: str = ""
    url: str = ""
    description: str = ""
    raw_text: str = ""          # post text, used by email regex
    hr_email: Optional[str] = None
    hr_name: str = ""
    resume_path: Optional[str] = None
    email_subject: str = ""
    email_body: str = ""
    status: str = "new"         # new|skipped|drafted|sent|failed
    note: str = ""


class AgentState(TypedDict):
    skills: str
    location: str
    provider: str
    api_key: str
    model: str
    run_id: str
    leads: list
    current_index: int
    done: bool
    sent_count: int
    target_emails: int       # keep hunting until this many emails are sent
    scrape_round: int        # how many times we've (re)scraped — bounds the loop
    sources_exhausted: bool  # set when a rescrape adds zero new leads
    sent_emails: list        # addresses already emailed this run (dedupe)
    profile: dict
    demo_recipient: str


def new_state(skills, location, provider, api_key, model,
              run_id="", target_emails=5, profile=None, demo_recipient="") -> AgentState:
    from app.config import USER_PROFILE
    return AgentState(
        skills=skills, location=location, provider=provider,
        api_key=api_key, model=model, run_id=run_id,
        leads=[], current_index=0, done=False, sent_count=0,
        target_emails=max(1, int(target_emails or 1)),
        scrape_round=0, sources_exhausted=False, sent_emails=[],
        profile=profile or USER_PROFILE, demo_recipient=demo_recipient
    )
