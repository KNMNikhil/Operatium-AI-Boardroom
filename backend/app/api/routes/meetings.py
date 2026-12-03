import json
import re

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from langchain_core.messages import HumanMessage

from app.agents import get_executive
from app.cache import invalidate_cache
from app.db.models import MeetingCreate
from app.db.queries import find_by_id, latest_report, list_messages
from app.db.supabase_client import get_supabase
from app.dependencies import limiter
from app.errors import ConfigurationError
from app.logger import logger
from app.orchestrator.graph import run_followup, run_meeting, set_meeting_status
from app.orchestrator.report import get_or_create_report
from app.tasks import run_in_background

router = APIRouter(prefix="/api/meetings", tags=["meetings"])

MAX_QUESTION_LENGTH = 3000


def require_meeting(meeting_id: str) -> tuple[dict, dict]:
    meeting = find_by_id("meetings", meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    startup = find_by_id("startups", meeting["startup_id"])
    if not startup:
        raise HTTPException(status_code=404, detail="Startup not found")
    return meeting, startup


async def forget_cached_startup(startup_id: str) -> None:
    await invalidate_cache("startups:page:*")
    await invalidate_cache(f"startup:{startup_id}:details")


def open_meeting(startup: dict, meeting_type: str, executives: list[str]) -> dict:
    db = get_supabase()
    meeting = db.table("meetings").insert({
        "startup_id": startup["id"],
        "meeting_type": meeting_type,
        "executives": executives,
        "status": "pending",
    }).execute().data[0]
    db.table("startups").update(
        {"meeting_count": (startup.get("meeting_count") or 0) + 1}
    ).eq("id", startup["id"]).execute()
    return meeting


@router.post("", response_model=dict)
@limiter.limit("10/minute")
async def create_meeting(request: Request, payload: MeetingCreate):
    startup = find_by_id("startups", payload.startup_id)
    if not startup:
        raise HTTPException(status_code=404, detail="Startup not found")

    if payload.updates and payload.updates.strip():
        startup["description"] += f"\n\n[UPDATES SINCE LAST MEETING]:\n{payload.updates.strip()}"
        get_supabase().table("startups").update(
            {"description": startup["description"]}
        ).eq("id", startup["id"]).execute()

    meeting = open_meeting(startup, payload.meeting_type, payload.executives)
    await forget_cached_startup(startup["id"])
    return meeting


@router.get("/{meeting_id}", response_model=dict)
@limiter.limit("60/minute")
async def get_meeting(request: Request, meeting_id: str):
    meeting, startup = require_meeting(meeting_id)
    return {
        **meeting,
        "startup": startup,
        "messages": list_messages(meeting_id),
        "report": latest_report(meeting_id),
    }


@router.post("/{meeting_id}/report", response_model=dict)
@limiter.limit("10/minute")
async def generate_report(request: Request, meeting_id: str):
    try:
        report = await get_or_create_report(meeting_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return {"status": "ok", "report": report}


@router.post("/{meeting_id}/end", response_model=dict)
@limiter.limit("10/minute")
async def end_meeting(request: Request, meeting_id: str):
    meeting, _ = require_meeting(meeting_id)
    set_meeting_status(meeting_id, "completed")
    await forget_cached_startup(meeting["startup_id"])
    return {"status": "ok"}


def parse_pivot(text: str, startup: dict) -> tuple[str, str]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    name = str(data.get("name") or f"{startup['name']} (Pivoted)")
    description = str(data.get("description") or text).strip()
    if len(description) < 10:
        raise HTTPException(status_code=502, detail="The board could not come up with a pivot. Please try again.")
    return name[:100], description[:10000]


@router.post("/{meeting_id}/pivot", response_model=dict)
@limiter.limit("5/minute")
async def pivot_meeting(request: Request, meeting_id: str):
    """Rework a weak idea into an adjacent one and open a fresh meeting for it."""
    meeting, startup = require_meeting(meeting_id)
    prompt = f"""We need to PIVOT this startup idea because it scored poorly in the boardroom.
Startup Name: {startup['name']}
Industry: {startup['industry']}
Original Description: {startup['description']}

Turn it into a profitable, realistic adjacent business that solves the root problem in a much better way.
Respond ONLY with a JSON object in this format: {{"name": "New Name", "description": "New detailed description."}}"""

    response = await get_executive("CEO").llm.ainvoke([HumanMessage(content=prompt)])
    name, description = parse_pivot(response.content, startup)

    pivoted = get_supabase().table("startups").insert({
        "name": name,
        "description": description,
        "industry": startup["industry"],
        "executives": meeting["executives"],
    }).execute().data[0]
    new_meeting = open_meeting(pivoted, meeting["meeting_type"], meeting["executives"])
    await forget_cached_startup(pivoted["id"])
    return {"status": "ok", "startup_id": pivoted["id"], "meeting_id": new_meeting["id"], "name": name}


@router.websocket("/ws/{meeting_id}")
async def meeting_websocket(websocket: WebSocket, meeting_id: str):
    """Stream one exchange: either the meeting itself or the answer to a follow-up.

    The client sends {} to start or resume, or {"followup_question": "..."}.
    """
    await websocket.accept()
    try:
        request = await websocket.receive_json()
        meeting, startup = require_meeting(meeting_id)
        question = str(request.get("followup_question") or "").strip()[:MAX_QUESTION_LENGTH]

        if question:
            await run_followup(meeting, startup, question, websocket.send_json)
        elif meeting["status"] != "completed":
            await run_meeting(meeting, startup, websocket.send_json)
            await forget_cached_startup(startup["id"])
            # Prepared ahead of time so the report opens quickly.
            run_in_background(get_or_create_report(meeting_id), name="draft_report")

        await websocket.send_json({"type": "meeting_complete"})
        await websocket.close()
    except WebSocketDisconnect:
        logger.info("ws_client_disconnected", meeting_id=meeting_id)
    except Exception as e:
        logger.error("ws_error", meeting_id=meeting_id, error=str(e), exc_info=True)
        if isinstance(e, HTTPException):
            message = e.detail
        elif isinstance(e, ConfigurationError):
            message = str(e)
        else:
            message = "The board hit a problem. Check that Ollama is running, then reload to resume."
        try:
            await websocket.send_json({"type": "error", "data": message})
            await websocket.close()
        except Exception:
            pass
