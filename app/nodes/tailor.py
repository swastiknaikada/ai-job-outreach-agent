"""Node: tailor_resume — pick best resume, lightly tailor, attach path to lead."""
from app.llm import get_llm
from app.config import RESUMES_DIR
from app.resume_tailor import pick_best_resume, tailor_resume
from app import events


def _current(state):
    return state["leads"][state["current_index"]]


def tailor_resume_node(state: dict) -> dict:
    rid = state.get("run_id", "")
    lead = _current(state)
    base = pick_best_resume(RESUMES_DIR, lead.title, lead.description)
    if base is None:
        events.emit(rid, {"node": "tailor", "status": "warn",
                          "message": "No resumes uploaded — sending without attachment"})
        return state
    try:
        llm = get_llm(state["provider"], state["api_key"], state["model"])
        final = tailor_resume(base, lead.title, lead.description, llm)
    except Exception:
        final = base
    lead.resume_path = str(final)
    events.emit(rid, {"node": "tailor", "status": "done",
                      "message": f"Resume ready: {final.name if hasattr(final,'name') else final}"})
    return state
