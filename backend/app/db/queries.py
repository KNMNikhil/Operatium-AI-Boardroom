from typing import Optional

from app.db.supabase_client import get_supabase


def find_by_id(table: str, row_id: str) -> Optional[dict]:
    rows = get_supabase().table(table).select("*").eq("id", row_id).limit(1).execute().data
    return rows[0] if rows else None


def list_messages(meeting_id: str) -> list[dict]:
    query = get_supabase().table("meeting_messages").select("*").eq("meeting_id", meeting_id)
    return query.order("sequence_order").execute().data or []


def save_message(meeting_id: str, role: str, content: str, stage: str, message_type: str) -> None:
    existing = list_messages(meeting_id)
    last = existing[-1]["sequence_order"] if existing else 0
    get_supabase().table("meeting_messages").insert({
        "meeting_id": meeting_id,
        "executive_role": role,
        "content": content,
        "stage": stage,
        "message_type": message_type,
        "sequence_order": last + 1,
    }).execute()


def latest_report(meeting_id: str) -> Optional[dict]:
    query = get_supabase().table("reports").select("*").eq("meeting_id", meeting_id)
    rows = query.order("created_at", desc=True).limit(1).execute().data
    return rows[0] if rows else None
