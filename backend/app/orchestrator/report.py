import asyncio
from collections import defaultdict

from langchain_core.messages import HumanMessage, SystemMessage

from app.cache import invalidate_cache
from app.db.queries import find_by_id, latest_report, list_messages
from app.db.supabase_client import get_supabase
from app.llm import build_llm
from app.orchestrator.report_parser import parse_report
from app.orchestrator.state import STAGE_ANALYSIS, STAGE_FOLLOWUP

PROMOTION_THRESHOLD = 30

_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


def build_report_prompt(startup: dict, messages: list[dict]) -> str:
    history = "\n\n".join(f"**{m['executive_role']} ({m['stage'].upper()})**: {m['content']}" for m in messages)
    return f"""The executive board has finished discussing the startup concept.
It is time to make a final strategic verdict and generate a structured report.

Startup Name: {startup['name']}
Industry: {startup['industry']}
Concept: {startup['description']}

Meeting transcript:
{history}

Format your output exactly as follows.
You are writing for a non-technical audience, so use simple everyday English. If you must use a complex business or technical term, format it as [[Term|Simple 1-2 line explanation]].

**CLOSING STATEMENT**:
[1-2 sentences thanking the team and concluding the meeting]

**VALIDATION SCORE**: [0-100]

**ELEVATOR PITCH**:
[One sentence explaining the idea simply]

**DASHBOARD METRICS**:
- Market Potential: [0-10]
- Technical Feasibility: [0-10]
- Revenue Potential: [0-10]
- Execution Difficulty: [0-10]
- Investor Readiness: [0-10]

**STRENGTHS**:
- [Three strengths, one per bullet]

**CRITICAL RISKS TO WATCH**:
- [Three risks, one per bullet]

**RECOMMENDATIONS**:
- [Three recommendations, one per bullet]

**KEY DECISIONS**:
1. [Five actionable decisions the team agreed on, one per line]

**IMMEDIATE NEXT STEPS**:
1. [Three steps for the first 30 days]

**ASSUMPTION REGISTRY**:
- [Assumptions the team made]

**KILL CRITERIA**:
- IF [failure condition] -> KILL IT

**CUSTOMER INTERVIEW PLAYBOOK**:
[A short interview script and what to listen for]

**COMPETITIVE THREAT ASSESSMENT**:
[Top competitors, how fast they move, and the threat level]

**BURN RATE CALCULATION**:
[Estimated monthly burn, runway and funding needs]
"""


def qa_history(messages: list[dict]) -> list[dict]:
    pairs, question = [], None
    for message in messages:
        if message["stage"] != STAGE_FOLLOWUP:
            continue
        if message["executive_role"] == "Founder":
            question = message["content"]
        elif question:
            pairs.append({"question": question, "answer": message["content"]})
            question = None
    return pairs


async def _ask_ceo(prompt: str) -> str:
    messages = [
        SystemMessage(content="You are the CEO summarising the meeting into a report."),
        HumanMessage(content=prompt),
    ]
    response = await build_llm(temperature=0.7).ainvoke(messages)
    return response.content


def _save(startup: dict, meeting_id: str, content: dict) -> dict:
    db = get_supabase()
    saved = db.table("reports").insert({
        "startup_id": startup["id"],
        "meeting_id": meeting_id,
        "report_type": "full",
        "content": content,
    }).execute().data[0]

    db.table("decisions").delete().eq("meeting_id", meeting_id).execute()
    if content["decisions"]:
        db.table("decisions").insert([
            {
                "startup_id": startup["id"],
                "meeting_id": meeting_id,
                "decision_text": decision,
                "made_by": "CEO",
                "decision_type": "strategic",
            }
            for decision in content["decisions"]
        ]).execute()

    changes = {"validation_score": content["validation_score"]}
    if startup.get("stage") == "idea" and content["validation_score"] > PROMOTION_THRESHOLD:
        changes["stage"] = "validation"
    db.table("startups").update(changes).eq("id", startup["id"]).execute()
    return saved


async def get_or_create_report(meeting_id: str) -> dict:
    """Return the report for a meeting, regenerating it only if the discussion moved on."""
    async with _locks[meeting_id]:
        meeting = find_by_id("meetings", meeting_id)
        if not meeting:
            raise LookupError("Meeting not found")
        messages = list_messages(meeting_id)
        if not messages:
            raise ValueError("The board has not discussed anything yet.")

        existing = latest_report(meeting_id)
        if existing and existing["content"].get("message_count") == len(messages):
            return existing

        startup = find_by_id("startups", meeting["startup_id"])
        text = await _ask_ceo(build_report_prompt(startup, messages))
        content = {
            **parse_report(text),
            "analysis": {m["executive_role"]: m["content"] for m in messages if m["stage"] == STAGE_ANALYSIS},
            "qa_history": qa_history(messages),
            "message_count": len(messages),
        }
        saved = _save(startup, meeting_id, content)

        await invalidate_cache("startups:page:*")
        await invalidate_cache(f"startup:{startup['id']}:details")
        return saved
