"""Parsing of the CEO's structured report.

The report prompt asks for a fixed Markdown layout. Small models drift from it,
so parsing is lenient and out-of-range numbers are clamped.
"""

import re

DASHBOARD_KEYS = (
    "Market Potential",
    "Technical Feasibility",
    "Revenue Potential",
    "Execution Difficulty",
    "Investor Readiness",
)

MAX_SCORE = 100
MAX_METRIC = 10

LIST_SECTIONS = {
    "strengths": "STRENGTHS",
    "risks": "CRITICAL RISKS",
    "recommendations": "RECOMMENDATIONS",
    "decisions": "KEY DECISIONS",
    "next_steps": "IMMEDIATE NEXT STEPS",
    "assumptions": "ASSUMPTION REGISTRY",
    "kill_criteria": "KILL CRITERIA",
}

TEXT_SECTIONS = {
    "elevator_pitch": "ELEVATOR PITCH",
    "interview_playbook": "CUSTOMER INTERVIEW PLAYBOOK",
    "competitor_threats": "COMPETITIVE THREAT ASSESSMENT",
    "burn_rate_calc": "BURN RATE CALCULATION",
}

HEADINGS = (
    "CLOSING STATEMENT",
    "VALIDATION SCORE",
    "DASHBOARD",
    *LIST_SECTIONS.values(),
    *TEXT_SECTIONS.values(),
)

BULLET = re.compile(r"^(?:[-*•]|\d+[.)])\s+(.*)")


def parse_validation_and_dashboard(decision_text: str) -> tuple[int, dict[str, int]]:
    """Return (validation_score 0-100, dashboard metrics 0-10 each).

    Missing or unparseable values default to 0.
    """
    validation_score = 0
    dashboard = {key: 0 for key in DASHBOARD_KEYS}

    for line in decision_text.split("\n"):
        line_upper = line.upper()
        if "VALIDATION SCORE" in line_upper:
            nums = re.findall(r"\d+", line.split("]")[-1] if "[0-100]" in line else line)
            if nums:
                validation_score = min(int(nums[0]), MAX_SCORE)
        for key in dashboard:
            if key.upper() in line_upper:
                idx = line_upper.find(key.upper()) + len(key)
                nums = re.findall(r"\d+", line[idx:])
                if nums:
                    dashboard[key] = min(int(nums[0]), MAX_METRIC)

    return validation_score, dashboard


def _heading(line: str):
    """Return (heading, trailing text) when a line opens a report section."""
    stripped = line.strip()
    bare = stripped.lstrip("#* ")
    marked_up = stripped.startswith(("#", "**"))
    for name in HEADINGS:
        if (marked_up and bare.upper().startswith(name)) or stripped.startswith(name):
            _, _, rest = bare[len(name):].partition(":")
            return name, rest.strip(" *")
    return None


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.split("\n"):
        heading = _heading(line)
        if heading:
            current, rest = heading
            sections[current] = [rest] if rest else []
        elif current:
            sections[current].append(line.strip())
    return sections


def _bullets(lines: list[str]) -> list[str]:
    return [match.group(1).strip() for line in lines if (match := BULLET.match(line))]


def parse_report(text: str) -> dict:
    score, dashboard = parse_validation_and_dashboard(text)
    sections = split_sections(text)
    report = {"validation_score": score, "dashboard": dashboard}
    for key, name in LIST_SECTIONS.items():
        report[key] = _bullets(sections.get(name, []))
    for key, name in TEXT_SECTIONS.items():
        report[key] = "\n".join(sections.get(name, [])).strip()
    return report
