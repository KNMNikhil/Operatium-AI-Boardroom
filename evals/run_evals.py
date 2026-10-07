"""Offline, deterministic evals for Operatium's own behaviour.

No LLM or network is needed. Two suites:

1. report_parsing — the CEO's decision text must be turned into a clamped
   validation score and dashboard metrics, even when the model misbehaves.
2. mode_gating   — Shark Tank / Investor Lens rules must reach an executive's
   system prompt only when the meeting type asks for them.

Run:  python evals/run_evals.py        (exit code 1 if any case fails)
"""

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))

from app.agents.executives.ceo import CEO  # noqa: E402
from app.orchestrator.report_parser import parse_validation_and_dashboard  # noqa: E402

SHARK_MARKER = "SHARK TANK MODE ENABLED"
INVESTOR_MARKER = "INVESTOR LENS ENABLED"


def load(name: str) -> list[dict]:
    return json.loads((ROOT / "cases" / f"{name}.json").read_text())


def run_report_parsing() -> list[tuple[str, bool]]:
    results = []
    for case in load("report_parsing"):
        score, dashboard = parse_validation_and_dashboard(case["text"])
        ok = score == case["expected_score"] and dashboard == case["expected_dashboard"]
        results.append((f"report_parsing: {case['name']}", ok))
    return results


class _CapturingLLM:
    """Stands in for the chat model and records the messages it receives."""

    def __init__(self):
        self.messages = []

    async def astream(self, messages):
        self.messages = messages
        return
        yield  # pragma: no cover - makes this an async generator


async def _system_prompt_for(meeting_type: str) -> str:
    exec_ = CEO()
    exec_._llm = _CapturingLLM()

    async def no_rag(*args, **kwargs):
        return ""

    exec_._retrieve_rag_context = no_rag
    async for _ in exec_.analyze("Acme", "A tool for testing", "SaaS", meeting_type=meeting_type):
        pass
    return exec_._llm.messages[0].content


def run_mode_gating() -> list[tuple[str, bool]]:
    results = []
    for case in load("mode_gating"):
        prompt = asyncio.run(_system_prompt_for(case["meeting_type"]))
        ok = (SHARK_MARKER in prompt) == case["expect_shark_tank"] and (
            INVESTOR_MARKER in prompt
        ) == case["expect_investor_lens"]
        results.append((f"mode_gating: {case['meeting_type']}", ok))
    return results


def main() -> int:
    results = run_report_parsing() + run_mode_gating()
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(ok for _, ok in results)
    print(f"\n{passed}/{len(results)} eval cases passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
