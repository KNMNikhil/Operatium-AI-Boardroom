from fakes import REPORT

from app.orchestrator.report_parser import parse_report


def test_sections_do_not_bleed_into_each_other():
    report = parse_report(REPORT.format(score=64))
    assert report["strengths"] == ["Clear audience", "Cheap to prototype", "Habit forming"]
    assert report["interview_playbook"] == "Ask how allowance is tracked today.\nListen for workarounds."
    assert report["burn_rate_calc"].startswith("About $18k")


def test_bullets_that_mention_a_section_name_stay_in_place():
    text = "**STRENGTHS**:\n- Recommendations: users already ask friends\n- Cheap\n**RECOMMENDATIONS**:\n- Ship"
    report = parse_report(text)
    assert report["strengths"] == ["Recommendations: users already ask friends", "Cheap"]
    assert report["recommendations"] == ["Ship"]


def test_markdown_headings_and_inline_values():
    report = parse_report("## VALIDATION SCORE: 41\n## ELEVATOR PITCH: Uber for ladders\n## STRENGTHS\n1) Simple")
    assert report["validation_score"] == 41
    assert report["elevator_pitch"] == "Uber for ladders"
    assert report["strengths"] == ["Simple"]


def test_echoed_template_range_is_not_read_as_a_score():
    assert parse_report("**VALIDATION SCORE**: [0-100] 83")["validation_score"] == 83
