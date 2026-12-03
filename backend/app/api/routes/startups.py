import json
import re

from fastapi import APIRouter, HTTPException, Query, Request
from langchain_core.messages import HumanMessage

from app.agents import get_executive
from app.cache import get_cached_or_fetch, invalidate_cache
from app.constants import INDUSTRIES
from app.db.models import ClassifyRequest, StartupCreate
from app.db.queries import find_by_id
from app.db.supabase_client import get_supabase
from app.dependencies import limiter
from app.logger import logger

router = APIRouter(prefix="/api/startups", tags=["startups"])

STAGES = ["idea", "research", "validation", "mvp", "testing", "launch", "scaling"]


def rows_for(table: str, startup_id: str, limit: int = 100) -> list[dict]:
    query = get_supabase().table(table).select("*").eq("startup_id", startup_id)
    return query.order("created_at", desc=True).limit(limit).execute().data


async def forget_cached_startup(startup_id: str) -> None:
    await invalidate_cache("startups:page:*")
    await invalidate_cache(f"startup:{startup_id}:details")


@router.post("", response_model=dict)
@limiter.limit("20/minute")
async def create_startup(request: Request, payload: StartupCreate):
    result = get_supabase().table("startups").insert(payload.model_dump()).execute()
    await invalidate_cache("startups:page:*")
    return result.data[0]


def parse_classification(text: str) -> dict:
    """Keep only industries from the known list. Raises ValueError without a usable primary."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON object in model response")
    data = json.loads(match.group(0))
    known = {name.lower(): name for name in INDUSTRIES}
    picks = {key: known.get(str(data.get(key, "")).strip().lower(), "") for key in ("primary", "secondary", "tertiary")}
    if picks["primary"] in ("", "Other"):
        raise ValueError("Model did not choose a primary industry")
    return picks


@router.post("/classify", response_model=dict)
@limiter.limit("20/minute")
async def classify_startup(request: Request, payload: ClassifyRequest):
    prompt = f"""Analyze the following startup description and categorize its industry.
Description: {payload.description}

Provide the Primary Industry, Secondary Industry, and an optional Tertiary Industry from this exact list:
{", ".join(INDUSTRIES)}.

RULES:
1. The Primary Industry MUST NOT be "Other". Select the closest specific match.
2. The Secondary Industry can be "Other" if nothing else applies.
3. The Tertiary Industry is optional and can be empty.

Return ONLY a JSON object with keys "primary", "secondary", and "tertiary"."""
    try:
        response = await get_executive("CEO").llm.ainvoke([HumanMessage(content=prompt)])
        return parse_classification(response.content)
    except Exception as e:
        # The form keeps its keyword-based guess when this fails.
        logger.warning("industry_classification_failed", error=str(e))
        raise HTTPException(status_code=503, detail="Automatic classification is unavailable")


@router.get("", response_model=list)
@limiter.limit("60/minute")
async def list_startups(request: Request, page: int = Query(1, ge=1), limit: int = Query(50, ge=1, le=100)):
    offset = (page - 1) * limit

    async def fetch():
        query = get_supabase().table("startups").select("*").order("created_at", desc=True)
        return query.range(offset, offset + limit - 1).execute().data

    return await get_cached_or_fetch(f"startups:page:{page}:limit:{limit}", fetch, ttl_seconds=60)


@router.get("/{startup_id}", response_model=dict)
@limiter.limit("60/minute")
async def get_startup(request: Request, startup_id: str):
    async def fetch():
        startup = find_by_id("startups", startup_id)
        if not startup:
            return None
        return {
            **startup,
            "meetings": rows_for("meetings", startup_id),
            "decisions": rows_for("decisions", startup_id, limit=20),
            "reports": rows_for("reports", startup_id),
        }

    data = await get_cached_or_fetch(f"startup:{startup_id}:details", fetch, ttl_seconds=120)
    if data is None:
        raise HTTPException(status_code=404, detail="Startup not found")
    return data


@router.patch("/{startup_id}/stage", response_model=dict)
@limiter.limit("30/minute")
async def update_stage(request: Request, startup_id: str, stage: str):
    if stage not in STAGES:
        raise HTTPException(status_code=400, detail=f"Invalid stage. Must be one of: {STAGES}")
    result = get_supabase().table("startups").update({"stage": stage}).eq("id", startup_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Startup not found")
    await forget_cached_startup(startup_id)
    return result.data[0]


@router.delete("/{startup_id}", response_model=dict)
@limiter.limit("60/minute")
async def delete_startup(request: Request, startup_id: str):
    db = get_supabase()
    # Meetings, messages and reports cascade; stored memory has no foreign key.
    db.table("knowledge_base").delete().eq("startup_id", startup_id).execute()
    result = db.table("startups").delete().eq("id", startup_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Startup not found")
    await forget_cached_startup(startup_id)
    return {"status": "ok", "deleted": startup_id}
