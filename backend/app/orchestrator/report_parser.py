"""Parsing of the CEO's structured decision report.

The decision stage asks the LLM for a fixed markdown layout (VALIDATION SCORE,
DASHBOARD METRICS, ...). These helpers turn that text into numbers the
dashboard can render, and clamp out-of-range values from a misbehaving model.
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


def parse_validation_and_dashboard(decision_text: str) -> tuple[int, dict[str, int]]:
    """Return (validation_score 0-100, dashboard metrics 0-10 each).

    Missing or unparseable values default to 0.
    """
    validation_score = 0
    dashboard = {key: 0 for key in DASHBOARD_KEYS}

    for line in decision_text.split("\n"):
        line_upper = line.upper()
        if "VALIDATION SCORE" in line_upper:
            nums = re.findall(r"\d+", line)
            if nums:
                validation_score = min(int(nums[0]), MAX_SCORE)
        for key in dashboard:
            if key.upper() in line_upper:
                idx = line_upper.find(key.upper())
                nums = re.findall(r"\d+", line[idx:])
                if nums:
                    dashboard[key] = min(int(nums[0]), MAX_METRIC)

    return validation_score, dashboard
