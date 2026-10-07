# Evals

Deterministic, offline checks of Operatium's own logic (no LLM, no API keys):

- **report_parsing** — decision-report text → clamped validation score and dashboard metrics.
- **mode_gating** — Shark Tank / Investor Lens rules appear in an executive's system prompt only when requested.

```bash
pip install -r backend/requirements-dev.txt
python evals/run_evals.py
```

Add cases to `evals/cases/*.json`; they are also run by `backend/tests/test_evals.py`.
