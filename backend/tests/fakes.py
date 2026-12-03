"""In-memory stand-ins for Supabase and the language model."""

import itertools
import json
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

DEFAULTS = {
    "startups": {"stage": "idea", "validation_score": 0, "meeting_count": 0},
    "meetings": {"status": "pending"},
}
CASCADES = ("meetings", "meeting_messages", "reports", "decisions")

_clock = itertools.count()


def _timestamp() -> str:
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=next(_clock))).isoformat()


class Query:
    def __init__(self, db, table):
        self.db, self.table = db, table
        self.action, self.payload = "select", None
        self.filters, self.ordering, self.window = [], None, None

    def select(self, *_):
        return self

    def insert(self, payload):
        self.action, self.payload = "insert", payload
        return self

    def update(self, payload):
        self.action, self.payload = "update", payload
        return self

    def delete(self):
        self.action = "delete"
        return self

    def eq(self, column, value):
        self.filters.append((column, value))
        return self

    def order(self, column, desc=False):
        self.ordering = (column, desc)
        return self

    def limit(self, count):
        self.window = (0, count - 1)
        return self

    def range(self, start, end):
        self.window = (start, end)
        return self

    def execute(self):
        rows = self.db.tables.setdefault(self.table, [])
        if self.action == "insert":
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            created = [
                {"id": str(uuid.uuid4()), "created_at": _timestamp(), **DEFAULTS.get(self.table, {}), **item}
                for item in items
            ]
            rows.extend(created)
            return SimpleNamespace(data=json.loads(json.dumps(created)))

        matched = [r for r in rows if all(r.get(c) == v for c, v in self.filters)]
        if self.action == "update":
            for row in matched:
                row.update(self.payload)
        elif self.action == "delete":
            self.db.tables[self.table] = [r for r in rows if r not in matched]
            if self.table == "startups":
                gone = {r["id"] for r in matched}
                for child in CASCADES:
                    self.db.tables[child] = [
                        r for r in self.db.tables.get(child, []) if r.get("startup_id") not in gone
                    ]
        if self.ordering:
            column, desc = self.ordering
            matched = sorted(matched, key=lambda r: r.get(column) or 0, reverse=desc)
        if self.window:
            matched = matched[self.window[0]: self.window[1] + 1]
        return SimpleNamespace(data=json.loads(json.dumps(matched)))


class FakeSupabase:
    def __init__(self):
        self.tables: dict[str, list[dict]] = {}

    def table(self, name):
        return Query(self, name)


REPORT = """**CLOSING STATEMENT**:
Thank you all.

**VALIDATION SCORE**: {score}

**ELEVATOR PITCH**:
A budgeting app that turns saving into a [[Game Loop|A repeatable cycle that keeps people playing]].

**DASHBOARD METRICS**:
- Market Potential: 7
- Technical Feasibility: 8
- Revenue Potential: 5
- Execution Difficulty: 6
- Investor Readiness: 4

**STRENGTHS**:
- Clear audience
- Cheap to prototype
- Habit forming

**CRITICAL RISKS TO WATCH**:
- Parents control the money
- Retention after month one
- Child data rules

**RECOMMENDATIONS**:
- Interview twenty parents
- Ship one savings goal first
- Price per family

**KEY DECISIONS**:
1. Launch with parents as the buyer
2. Build mobile first
3. Skip bank integrations at launch

**IMMEDIATE NEXT STEPS**:
1. Recruit testers
2. Prototype the goal screen

**ASSUMPTION REGISTRY**:
- Teens will log spending

**KILL CRITERIA**:
- IF fewer than 20% return after two weeks -> KILL IT

**CUSTOMER INTERVIEW PLAYBOOK**:
Ask how allowance is tracked today.
Listen for workarounds.

**COMPETITIVE THREAT ASSESSMENT**:
Greenlight is established. Threat level: high.

**BURN RATE CALCULATION**:
About $18k per month, giving 11 months of runway.
"""

FOLLOWUP = """Thanks folks.

## Recommended team
| Role | Count |
|---|---|
| Engineers | 2 |
| Designer | 1 |

- Timeline: **3-4 months**
- Budget: **$90k**
"""

PIVOT = {"name": "FamilyVault", "description": "A shared savings planner sold to parents of teenagers."}
CLASSIFICATION = {"primary": "FinTech", "secondary": "EdTech", "tertiary": ""}


class FakeLLM:
    def __init__(self, score: int = 72):
        self.score = score
        self.prompts: list[str] = []

    def reply(self, messages) -> str:
        prompt = messages[-1].content
        self.prompts.append(prompt)
        if "generate a structured report" in prompt:
            return REPORT.format(score=self.score)
        if "categorize its industry" in prompt:
            return json.dumps(CLASSIFICATION)
        if "PIVOT this startup" in prompt:
            return "```json\n" + json.dumps(PIVOT) + "\n```"
        if "FOUNDER'S QUESTION" in prompt:
            return FOLLOWUP
        if "debate stage" in prompt:
            return "I disagree: prove that parents will pay before building more."
        return "I see promise here, but who pays for it every month?"

    async def ainvoke(self, messages):
        return SimpleNamespace(content=self.reply(messages))

    async def astream(self, messages):
        for word in self.reply(messages).split(" "):
            yield SimpleNamespace(content=word + " ")


def install(db: FakeSupabase, llm: FakeLLM, patch) -> None:
    """Point the app at the fakes. `patch(obj, name, value)` sets an attribute."""
    from app.agents import EXECUTIVE_REGISTRY
    from app.agents.executives import growth_marketing
    from app.db import supabase_client, vector_store
    from app.dependencies import limiter
    from app.orchestrator import graph, report

    patch(supabase_client, "_client", db)
    for executive in EXECUTIVE_REGISTRY.values():
        patch(executive, "_llm", llm)
    patch(report, "build_llm", lambda **_: llm)
    patch(growth_marketing, "search_competitors", lambda query: [])
    patch(vector_store, "GOOGLE_API_KEY", "")
    patch(graph, "remember_meeting", _skip_memory)
    patch(limiter, "enabled", False)


async def _skip_memory(state):
    return None
