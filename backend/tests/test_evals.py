import importlib.util
from pathlib import Path

import pytest

_RUNNER = Path(__file__).resolve().parents[2] / "evals" / "run_evals.py"
_spec = importlib.util.spec_from_file_location("run_evals", _RUNNER)
run_evals = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_evals)


@pytest.mark.parametrize("name,ok", run_evals.run_report_parsing())
def test_report_parsing_eval(name, ok):
    assert ok, name


@pytest.mark.parametrize("name,ok", run_evals.run_mode_gating())
def test_mode_gating_eval(name, ok):
    assert ok, name
