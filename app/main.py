"""FastAPI app: serves the frontend, accepts resumes, starts hunts, streams events."""
import uuid
import json
import asyncio
import logging
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel

from app.config import (RESUMES_DIR, GRAPH_RECURSION_LIMIT,
                        GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DEMO_RECIPIENT,
                        DAILY_EMAIL_CAP, APIFY_READY)
from app.state import new_state
from app.graph import build_graph
from app.toolkit.email_sender import send_email
from app.toolkit.apify_pool import get_apify_pool
from app.toolkit.linkedin_posts import fetch_linkedin_leads
from app import events

logger = logging.getLogger("ai-agent.api")
app = FastAPI(title="AI Job-Outreach Agent")
FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


def _safe_name(filename: str) -> str:
    """Sanitize to a bare filename, rejecting path-traversal attempts."""
    name = Path(filename).name
    if not name or name != filename or ".." in name:
        raise HTTPException(400, "Invalid filename")
    return name


class HuntRequest(BaseModel):
    skills: str
    location: str = "Pune, Remote"
    provider: str = "opencode"
    api_key: str
    model: str = "deepseek-v4-flash-free"
    target_emails: int = 5
    applicant_name: str = ""
    applicant_email: str = ""
    applicant_phone: str = ""
    live_mode: bool = False


class SendRequest(BaseModel):
    to: str
    subject: str
    body: str
    resume_path: str = ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index():
    if FRONTEND.exists():
        return FRONTEND.read_text(encoding="utf-8")
    return "<h1>AI Job-Outreach Agent</h1><p>frontend/index.html missing</p>"


@app.post("/resumes")
async def upload_resume(file: UploadFile = File(...)):
    RESUMES_DIR.mkdir(parents=True, exist_ok=True)
    name = _safe_name(file.filename)
    dest = RESUMES_DIR / name
    dest.write_bytes(await file.read())
    return {"saved": name}


@app.get("/resumes")
def list_resumes():
    RESUMES_DIR.mkdir(parents=True, exist_ok=True)
    files = [p.name for p in RESUMES_DIR.iterdir() if p.is_file()]
    return {"files": sorted(files)}


@app.delete("/resumes/{name}")
def delete_resume(name: str):
    safe = _safe_name(name)
    target = RESUMES_DIR / safe
    if not target.exists():
        raise HTTPException(404, "File not found")
    target.unlink()
    return {"deleted": safe}


@app.get("/config")
def get_config():
    return {
        "demo_mode": bool(DEMO_RECIPIENT),
        "apify_ready": APIFY_READY,
        "gmail_ready": bool(GMAIL_ADDRESS and GMAIL_APP_PASSWORD),
    }


@app.get("/diagnose")
def diagnose():
    """Check if the system is properly configured for email discovery."""
    pool = get_apify_pool()
    try:
        linkedin_test = fetch_linkedin_leads("test", "Remote", per_query=1, days_back=1)
    except Exception as e:
        linkedin_test = []
        linkedin_error = str(e)
    return {
        "apify_client_installed": pool.available,
        "apify_tokens_found": len(pool._tokens),
        "apify_pool_status": pool.status() if pool.available else "no pool",
        "linkedin_test_leads": len(linkedin_test),
        "linkedin_test_error": linkedin_error if not linkedin_test else None,
        "gmail_ready": bool(GMAIL_ADDRESS and GMAIL_APP_PASSWORD),
        "demo_mode": bool(DEMO_RECIPIENT),
    }


def _run_graph_bg(state):
    try:
        build_graph().invoke(state, config={"recursion_limit": GRAPH_RECURSION_LIMIT})
    except Exception as e:
        events.emit(state["run_id"], {"node": "error", "status": "failed", "message": str(e)})
    finally:
        events.emit(state["run_id"], {"node": "end", "status": "done", "message": "Run finished"})


@app.post("/hunt")
async def hunt(req: HuntRequest):
    run_id = uuid.uuid4().hex[:8]
    events.reset(run_id)
    
    from app.config import USER_PROFILE
    profile = {
        "name": req.applicant_name.strip() or USER_PROFILE["name"],
        "email": req.applicant_email.strip() or USER_PROFILE["email"],
        "phone": req.applicant_phone.strip() or USER_PROFILE["phone"],
        "location": USER_PROFILE["location"],
    }
    
    # If live_mode is True, demo_recipient is empty string (sends to actual HR).
    # If live_mode is False, demo_recipient is the applicant's email or the system gmail address.
    demo_to = "" if req.live_mode else (req.applicant_email.strip() or GMAIL_ADDRESS)
    
    state = new_state(req.skills, req.location, req.provider, req.api_key, req.model,
                      run_id=run_id, target_emails=req.target_emails, profile=profile, demo_recipient=demo_to)
    # Cross-session dedupe: seed this run's skip-set with everyone we've already
    # emailed for real in past sessions, so the same lead is never contacted twice.
    if req.live_mode:
        from app.toolkit import sent_registry
        already = sent_registry.load_contacted_emails(live_only=True)
        state["sent_emails"] = sorted(already)
        if already:
            events.emit(run_id, {"node": "scrape", "status": "running",
                                 "message": f"Loaded {len(already)} previously-emailed contacts — will skip duplicates"})
    asyncio.get_event_loop().run_in_executor(None, _run_graph_bg, state)
    return {"run_id": run_id}


@app.get("/stream/{run_id}")
async def stream(run_id: str):
    async def gen():
        ended = False
        while not ended:
            for ev in events.drain(run_id):
                if ev.get("node") == "end":
                    ended = True
                yield {"data": json.dumps(ev)}
            await asyncio.sleep(0.4)
    return EventSourceResponse(gen())


@app.post("/send")
def manual_send(req: SendRequest):
    ok = send_email(to=req.to, subject=req.subject, body=req.body,
                    gmail_address=GMAIL_ADDRESS, gmail_password=GMAIL_APP_PASSWORD,
                    demo_recipient=DEMO_RECIPIENT, attachment=req.resume_path or None,
                    daily_cap=DAILY_EMAIL_CAP)
    return {"sent": ok}
