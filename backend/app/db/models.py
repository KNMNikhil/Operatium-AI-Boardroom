from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.constants import EXECUTIVE_ROLES


class StartupCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=10, max_length=10000)
    # Up to three industries joined with commas.
    industry: str = Field(..., min_length=2, max_length=150)
    executives: List[str] = Field(default_factory=lambda: list(EXECUTIVE_ROLES), min_length=1, max_length=10)


class MeetingCreate(BaseModel):
    startup_id: str = Field(..., min_length=36, max_length=36)
    meeting_type: str = Field(default="full_board", max_length=50)
    executives: List[str] = Field(..., min_length=1, max_length=10)
    updates: Optional[str] = Field(default=None, max_length=3000)


class ClassifyRequest(BaseModel):
    description: str = Field(..., min_length=5, max_length=10000)
