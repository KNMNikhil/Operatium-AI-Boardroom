from typing import TypedDict

STAGE_ANALYSIS = "analysis"
STAGE_DEBATE = "debate"
STAGE_FOLLOWUP = "followup"


class MeetingState(TypedDict):
    meeting_id: str
    startup_id: str
    startup_name: str
    startup_description: str
    industry: str
    executives: list[str]
    meeting_type: str
    # Messages already saved for this meeting, so a dropped connection can resume.
    history: list[dict]
    analyses: dict[str, str]
    debate_responses: dict[str, str]
