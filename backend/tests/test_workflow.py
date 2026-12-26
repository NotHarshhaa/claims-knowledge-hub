import pytest

from app.agents.comparison_agent import ExtraFindings
from app.agents.investigation_planner import ExtraSteps
from app.core.access import AccessScope
from app.core.config import get_settings
from app.evaluation.runner import load_cases, run_case
from app.schemas.auth import Role
from app.services import analysis
from app.services.llm import LLMError

SCOPE = AccessScope("test", Role.ADJUSTER, frozenset(["west", "central"]))


@pytest.mark.parametrize("case", load_cases(get_settings().data_dir), ids=lambda case: case["id"])
def test_evaluation_case(session, case):
    assert run_case(session, case).failures == []


class FakeModel:
    """Returns one supported and one unsupported item for each request."""

    def __init__(self):
        self.prompts = []

    def generate(self, task, prompt, schema, usage):
        self.prompts.append(prompt)
        usage.calls += 1
        if schema is ExtraFindings:
            old = prompt.split("historical claim ")[1].split(".")[0]
            good = {
                "dimension": "incident",
                "text": "Wet road.",
                "citations": [old],
                "material": False,
            }
            bad = {**good, "text": "Invented.", "citations": ["NOPE-1"]}
            return ExtraFindings(similarities=[good, bad], differences=[])
        if schema is ExtraSteps:
            step = {"action": "Check tyre wear", "rationale": "Wet road.", "citations": ["IN-101"]}
            return ExtraSteps(steps=[step, {**step, "citations": ["HC-107"]}])
        raise LLMError("Not available.")


def test_model_output_is_checked_before_it_is_shown(session, claims, monkeypatch):
    model = FakeModel()
    monkeypatch.setattr(analysis, "get_llm", lambda: model)
    result, metrics = analysis.analyze(session, claims["NEW-001"], SCOPE)

    texts = [item.text for match in result.historical_matches for item in match.similarities]
    assert "Wet road." in texts
    assert "Invented." not in texts
    suggested = [item for item in result.recommendations if item.basis == "llm"]
    assert [item.action for item in suggested] == ["Check tyre wear"]
    # One invented finding per match, plus the step that cites a claim the user cannot see.
    assert metrics.statements_removed == len(result.historical_matches) + 1
    assert any("keyword rules only" in warning for warning in result.warnings)


def test_personal_details_never_reach_the_model(session, claims, monkeypatch):
    model = FakeModel()
    monkeypatch.setattr(analysis, "get_llm", lambda: model)
    claim = claims["NEW-001"].model_copy(deep=True)
    claim.description += " Rowan Castellane can be reached at 555-010-1234."
    analysis.analyze(session, claim, SCOPE)
    sent = "\n".join(model.prompts)
    assert model.prompts
    assert "Castellane" not in sent
    assert "555-010-1234" not in sent


def test_every_statement_has_a_citation(session, claims):
    result, _ = analysis.analyze(session, claims["NEW-001"], SCOPE)
    statements = [
        item
        for match in result.historical_matches
        for item in match.similarities + match.differences
    ]
    assert statements
    assert all(item.citations for item in statements + result.recommendations)
    assert result.human_review_required is True
