"""FastAPI app: serves the frontend, accepts resumes, starts hunts, streams events."""
import uuid
import json
import asyncio
import logging
from pathlib import Path
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel

from app.config import RESUMES_DIR
from app.config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DEMO_RECIPIENT, DAILY_EMAIL_CAP
from app.state import new_state
from app.graph import build_graph
from app.toolkit.email_sender import send_email
from app import events

logger = logging.getLogger("ai-agent.api")
app = FastAPI(title="AI Job-Outreach Agent")
FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


class HuntRequest(BaseModel):
    skills: str
    location: str = "Pune, Remote"
    provider: str = "opencode"
    api_key: str
    model: str = "deepseek-v4-flash-free"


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
    dest = Path(RESUMES_DIR) / file.filename
    dest.write_bytes(await file.read())
    return {"saved": file.filename}


def _run_graph_bg(state):
    """Run the compiled graph to completion (blocking, in a worker thread)."""
    try:
        build_graph().invoke(state, config={"recursion_limit": 200})
    except Exception as e:
        events.emit(state["run_id"], {"node": "error", "status": "failed", "message": str(e)})
    finally:
        events.emit(state["run_id"], {"node": "end", "status": "done", "message": "Run finished"})


@app.post("/hunt")
async def hunt(req: HuntRequest):
    run_id = uuid.uuid4().hex[:8]
    events.reset(run_id)
    state = new_state(req.skills, req.location, req.provider, req.api_key, req.model, run_id=run_id)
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
