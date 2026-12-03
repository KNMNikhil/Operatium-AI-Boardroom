from app.orchestrator.graph import CLOSING_STATEMENT

BOARD = ["CEO", "CTO", "Growth & Marketing"]


def start(client, executives=BOARD, meeting_type="full_board"):
    startup = client.post("/api/startups", json={
        "name": "PennyPal",
        "description": "Budgeting for teens\n\n[CAPITAL: $50k]\n[STAGE: Pre-Seed]",
        "industry": "FinTech, EdTech",
        "executives": executives,
    }).json()
    meeting = client.post("/api/meetings", json={
        "startup_id": startup["id"], "meeting_type": meeting_type, "executives": executives,
    }).json()
    return startup, meeting


def converse(client, meeting_id, request=None):
    events = []
    with client.websocket_connect(f"/api/meetings/ws/{meeting_id}") as ws:
        ws.send_json(request or {})
        while not events or events[-1]["type"] not in ("meeting_complete", "error"):
            events.append(ws.receive_json())
    return events


def spoken(events):
    return [(e["executive"], e["stage"]) for e in events if e["type"] == "message_complete"]


def test_full_meeting(client, llm):
    startup, meeting = start(client)
    events = converse(client, meeting["id"])

    assert events[-1]["type"] == "meeting_complete"
    assert spoken(events) == [
        ("CEO", "analysis"), ("CTO", "analysis"), ("Growth & Marketing", "analysis"),
        ("CEO", "debate"), ("CTO", "debate"), ("CEO", "debate"),
    ]
    saved = client.get(f"/api/meetings/{meeting['id']}").json()
    assert saved["status"] == "completed"
    assert saved["messages"][-1]["content"] == CLOSING_STATEMENT
    assert [m["sequence_order"] for m in saved["messages"]] == [1, 2, 3, 4, 5, 6]
    assert any("[CAPITAL: $50k]" in prompt for prompt in llm.prompts)


def test_reopening_a_finished_meeting_does_not_repeat_it(client):
    _, meeting = start(client)
    converse(client, meeting["id"])
    assert converse(client, meeting["id"]) == [{"type": "meeting_complete"}]
    assert len(client.get(f"/api/meetings/{meeting['id']}").json()["messages"]) == 6


def test_interrupted_meeting_resumes_where_it_stopped(client, db):
    _, meeting = start(client)
    db.table("meeting_messages").insert({
        "meeting_id": meeting["id"], "executive_role": "CEO", "content": "Already said",
        "stage": "analysis", "message_type": "analysis", "sequence_order": 1,
    }).execute()

    events = converse(client, meeting["id"])
    assert ("CEO", "analysis") not in spoken(events)
    assert ("CTO", "analysis") in spoken(events)


def test_followup_is_answered_even_without_the_ceo_selected(client):
    _, meeting = start(client, executives=["CTO"])
    converse(client, meeting["id"])
    events = converse(client, meeting["id"], {"followup_question": "How big a team do we need?"})

    assert spoken(events) == [("CEO", "followup")]
    messages = client.get(f"/api/meetings/{meeting['id']}").json()["messages"]
    assert [m["executive_role"] for m in messages[-2:]] == ["Founder", "CEO"]


def test_report_has_every_section_and_is_reused(client):
    startup, meeting = start(client)
    converse(client, meeting["id"])
    converse(client, meeting["id"], {"followup_question": "How big a team do we need?"})

    report = client.post(f"/api/meetings/{meeting['id']}/report").json()["report"]
    content = report["content"]
    assert content["validation_score"] == 72
    assert content["dashboard"]["Technical Feasibility"] == 8
    for section in (
        "elevator_pitch", "strengths", "risks", "recommendations", "decisions", "next_steps",
        "assumptions", "kill_criteria", "interview_playbook", "competitor_threats",
        "burn_rate_calc", "analysis", "qa_history",
    ):
        assert content[section], section

    again = client.post(f"/api/meetings/{meeting['id']}/report").json()["report"]
    assert again["id"] == report["id"]

    details = client.get(f"/api/startups/{startup['id']}").json()
    assert details["validation_score"] == 72
    assert details["stage"] == "validation"
    assert len(details["decisions"]) == 3
    assert details["reports"][0]["content"]["strengths"]


def test_report_needs_a_discussion(client):
    _, meeting = start(client)
    assert client.post(f"/api/meetings/{meeting['id']}/report").status_code == 409


def test_new_session_records_what_changed(client):
    startup, _ = start(client)
    client.post("/api/meetings", json={
        "startup_id": startup["id"], "executives": BOARD, "updates": "Interviewed 10 parents",
    })
    details = client.get(f"/api/startups/{startup['id']}").json()
    assert "Interviewed 10 parents" in details["description"]
    assert details["meeting_count"] == 2


def test_pivot_creates_a_startup_with_a_meeting_ready_to_run(client):
    _, meeting = start(client, meeting_type="shark_tank")
    pivot = client.post(f"/api/meetings/{meeting['id']}/pivot").json()

    assert pivot["name"] == "FamilyVault"
    created = client.get(f"/api/meetings/{pivot['meeting_id']}").json()
    assert created["meeting_type"] == "shark_tank"
    assert created["executives"] == BOARD


def test_modes_reach_the_followup_answer(client, llm, monkeypatch):
    systems = []
    original = llm.reply
    monkeypatch.setattr(llm, "reply", lambda messages: systems.append(messages[0].content) or original(messages))
    _, meeting = start(client, meeting_type="shark_tank,investor_lens")
    converse(client, meeting["id"], {"followup_question": "Is this fundable?"})
    assert "SHARK TANK MODE ENABLED" in systems[-1]
    assert "INVESTOR LENS ENABLED" in systems[-1]


def test_model_failure_reaches_the_client(client, llm, monkeypatch):
    def broken(messages):
        raise ConnectionError("connection refused")

    monkeypatch.setattr(llm, "reply", broken)
    _, meeting = start(client)
    events = converse(client, meeting["id"])
    assert events[-1]["type"] == "error"
    assert "Ollama" in events[-1]["data"]
