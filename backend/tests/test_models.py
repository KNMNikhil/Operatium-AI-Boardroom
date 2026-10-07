import pytest
from pydantic import ValidationError

from app.db.models import MeetingCreate, StartupCreate


def test_startup_create_applies_default_executives():
    startup = StartupCreate(name="Acme", description="A sufficiently long description", industry="SaaS")
    assert "CEO" in startup.executives
    assert len(startup.executives) == 7


def test_startup_create_rejects_short_name():
    with pytest.raises(ValidationError):
        StartupCreate(name="A", description="A sufficiently long description", industry="SaaS")


def test_startup_create_rejects_short_description():
    with pytest.raises(ValidationError):
        StartupCreate(name="Acme", description="too short", industry="SaaS")


def test_meeting_create_requires_uuid_length_startup_id():
    with pytest.raises(ValidationError):
        MeetingCreate(startup_id="not-a-uuid", executives=["CEO"])


def test_meeting_create_default_type():
    meeting = MeetingCreate(startup_id="0" * 36, executives=["CEO"])
    assert meeting.meeting_type == "full_board"
