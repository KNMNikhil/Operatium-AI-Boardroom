"""The live board meeting: every executive analyses the idea, then a core group debates it."""

import asyncio
from datetime import datetime, timezone
from typing import AsyncIterator, Awaitable, Callable

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

from app.agents import get_executive, get_executives
from app.db.queries import list_messages, save_message
from app.db.supabase_client import get_supabase
from app.logger import logger
from app.orchestrator.state import STAGE_ANALYSIS, STAGE_DEBATE, STAGE_FOLLOWUP, MeetingState
from app.tasks import run_in_background

EventSink = Callable[[dict], Awaitable[None]]

DEBATERS = ("CEO", "CTO", "Product Manager", "Investor & Risk Advisor")
CLOSING_STATEMENT = "That's all folks, thanks for your help and information. The floor is open for any questions."


async def _words(text: str, delay: float = 0.05) -> AsyncIterator[str]:
    for word in text.split():
        yield word + " "
        await asyncio.sleep(delay)


async def _speak(emit: EventSink, stage: str, role: str, tokens: AsyncIterator[str]) -> str:
    event = {"executive": role, "stage": stage}
    await emit({"type": "speaking", **event})
    parts = []
    async for token in tokens:
        parts.append(token)
        await emit({"type": "token", "token": token, **event})
    await emit({"type": "message_complete", **event})
    return "".join(parts).strip()


def _spoken(history: list[dict], stage: str) -> dict[str, str]:
    return {
        m["executive_role"]: m["content"]
        for m in history
        if m["stage"] == stage and m["content"] != CLOSING_STATEMENT
    }


def build_meeting_graph(emit: EventSink):
    async def analysis(state: MeetingState) -> dict:
        analyses = _spoken(state["history"], STAGE_ANALYSIS)
        await emit({"type": "stage_change", "stage": STAGE_ANALYSIS})

        for role, executive in get_executives(state["executives"]).items():
            if role in analyses:
                continue
            tokens = executive.analyze(
                state["startup_name"],
                state["startup_description"],
                state["industry"],
                startup_id=state["startup_id"],
                meeting_type=state["meeting_type"],
            )
            analyses[role] = await _speak(emit, STAGE_ANALYSIS, role, tokens)
            save_message(state["meeting_id"], role, analyses[role], STAGE_ANALYSIS, "analysis")

        return {"analyses": analyses}

    async def debate(state: MeetingState) -> dict:
        responses = _spoken(state["history"], STAGE_DEBATE)
        await emit({"type": "stage_change", "stage": STAGE_DEBATE})

        for role, executive in get_executives(state["executives"]).items():
            if role not in DEBATERS or role in responses:
                continue
            tokens = executive.debate(
                state["startup_name"],
                state["analyses"],
                state["analyses"].get(role, ""),
                startup_id=state["startup_id"],
                meeting_type=state["meeting_type"],
            )
            responses[role] = await _speak(emit, STAGE_DEBATE, role, tokens)
            save_message(state["meeting_id"], role, responses[role], STAGE_DEBATE, "debate")

        if not any(m["content"] == CLOSING_STATEMENT for m in state["history"]):
            await _speak(emit, STAGE_DEBATE, "CEO", _words(CLOSING_STATEMENT))
            save_message(state["meeting_id"], "CEO", CLOSING_STATEMENT, STAGE_DEBATE, "debate")

        return {"debate_responses": responses}

    graph = StateGraph(MeetingState)
    graph.add_node("analysis", analysis)
    graph.add_node("debate", debate)
    graph.set_entry_point("analysis")
    graph.add_edge("analysis", "debate")
    graph.add_edge("debate", END)
    return graph.compile()


def set_meeting_status(meeting_id: str, status: str) -> None:
    changes = {"status": status}
    if status == "completed":
        changes["completed_at"] = datetime.now(timezone.utc).isoformat()
    get_supabase().table("meetings").update(changes).eq("id", meeting_id).execute()


async def run_meeting(meeting: dict, startup: dict, emit: EventSink) -> None:
    state: MeetingState = {
        "meeting_id": meeting["id"],
        "startup_id": startup["id"],
        "startup_name": startup["name"],
        "startup_description": startup["description"],
        "industry": startup["industry"],
        "executives": meeting["executives"],
        "meeting_type": meeting["meeting_type"],
        "history": list_messages(meeting["id"]),
        "analyses": {},
        "debate_responses": {},
    }
    set_meeting_status(meeting["id"], "analyzing")
    final_state = await build_meeting_graph(emit).ainvoke(state)
    set_meeting_status(meeting["id"], "completed")
    run_in_background(remember_meeting(final_state), name="remember_meeting")


async def run_followup(meeting: dict, startup: dict, question: str, emit: EventSink) -> None:
    """The CEO answers a founder's question on behalf of the board."""
    history = "\n".join(
        f"[{m['stage'].upper()}] {m['executive_role']}: {m['content'][:200]}"
        for m in list_messages(meeting["id"])[-20:]
    )
    save_message(meeting["id"], "Founder", question, STAGE_FOLLOWUP, "question")

    name = startup["name"]
    prompt = f"""You are the CEO of {name}'s executive board. Using the meeting history below, answer the founder's follow-up question.

STARTUP: {name}
DESCRIPTION: {startup['description']}

MEETING HISTORY:
{history}

FOUNDER'S QUESTION: "{question}"

Give a structured, direct and complete answer. Do not summarise the discussion; answer the question itself.
If the founder asks for estimates (timelines, team size, budget, metrics), give explicit figures with a short rationale instead of "it depends".
If the founder names a currency, express every financial figure in that currency.
Use Markdown (headings, bullet points, tables) to keep it easy to scan.
Start your answer exactly with: "Thanks folks."
Use the exact startup name "{name}"."""

    ceo = get_executive("CEO")

    async def tokens():
        messages = [ceo.system_message(meeting["meeting_type"]), HumanMessage(content=prompt)]
        async for chunk in ceo.llm.astream(messages):
            if chunk.content:
                yield chunk.content

    await emit({"type": "stage_change", "stage": STAGE_FOLLOWUP})
    answer = await _speak(emit, STAGE_FOLLOWUP, "CEO", tokens())
    save_message(meeting["id"], "CEO", answer, STAGE_FOLLOWUP, "followup")


async def remember_meeting(state: MeetingState) -> None:
    """Store what was said as startup memory so later sessions can retrieve it."""
    from app.config import GOOGLE_API_KEY
    from app.db.vector_store import add_startup_memory

    if not GOOGLE_API_KEY:
        return

    name = state["startup_name"]
    entries = [
        (f"[{name}] {role} {category.title()}: {text}", {"category": category, "executive": role})
        for category, said in (("analysis", state["analyses"]), ("debate", state["debate_responses"]))
        for role, text in said.items()
    ]
    if not entries:
        return
    texts, metadata = zip(*entries)
    try:
        await add_startup_memory(state["startup_id"], list(texts), list(metadata), startup_name=name)
    except Exception as e:
        logger.warning("meeting_memory_failed", startup_id=state["startup_id"], error=str(e))
