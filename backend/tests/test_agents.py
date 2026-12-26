import pytest

from app.agents.claim_analyzer import analyze_claim, extract_with_rules
from app.agents.comparison_agent import compare_claims
from app.agents.evidence_validator import (
    find_contradictions,
    find_gaps_in_history,
    makes_decision,
    validate_match,
)
from app.agents.investigation_planner import plan_investigation
from app.agents.retrieval_agent import Candidate
from app.retrieval.reranker import structured_scores
from app.schemas.analysis import Dimension, Relevance, Statement, Verdict
from app.schemas.claims import ClaimAttributes, LiabilityContext, VehicleUse
from app.services.llm import LLMError, LLMUsage
from app.services.masking import mask_sensitive


def compare(new, old, attributes=None):
    attributes = attributes or new.attributes
    breakdown = structured_scores(attributes, old.attributes, 0.5, 0.5)
    return compare_claims(new, attributes, Candidate(old, 0.9, breakdown), Relevance.HIGH)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Struck at an intersection. Front bumper crushed.", "front_end_damage"),
        ("Damage in the neighborhood was limited to one mailbox.", None),
        ("Rear bumper and hood damaged.", "rear_end_damage"),
    ],
)
def test_rules_match_whole_words(text, expected):
    assert extract_with_rules(text).get("damage_category") == expected


def test_provided_attributes_are_never_overwritten(claims):
    claim = claims["NEW-001"].model_copy(deep=True)
    claim.description += " The insured was delivering food."
    claim.attributes.vehicle_use = VehicleUse.PERSONAL
    analysis = analyze_claim(claim, None, LLMUsage())
    assert analysis.attributes.vehicle_use == "personal"
    assert analysis.origins["vehicle_use"] == "provided"


def test_missing_attributes_are_read_from_the_text(claims):
    claim = claims["NEW-001"].model_copy(update={"attributes": ClaimAttributes()})
    analysis = analyze_claim(claim, None, LLMUsage())
    assert analysis.attributes.incident_context == "intersection_collision"
    assert analysis.origins["incident_context"] == "extracted"
    assert analysis.origins["liability_context"] == "unknown"
    assert "incident_report" in analysis.attributes.evidence_available


def test_analysis_continues_with_rules_when_the_model_fails(claims):
    class Failing:
        def generate(self, *args):
            raise LLMError("The language model request failed.")

    claim = claims["NEW-001"].model_copy(update={"attributes": ClaimAttributes()})
    analysis = analyze_claim(claim, Failing(), LLMUsage())
    assert analysis.attributes.loss_type == "vehicle_collision"
    assert "keyword rules only" in analysis.warnings[0]


def test_a_decisive_exclusion_makes_a_near_match(claims):
    match = compare(claims["NEW-001"], claims["HC-102"])
    assert match.comparability == "near_match"
    material = [item for item in match.differences if item.material]
    assert any("paid delivery use exclusion" in item.text for item in material)
    assert {"IN-102", "DOC-102"} <= set(match.evidence_references)


def test_a_similar_claim_is_comparable(claims):
    match = compare(claims["NEW-001"], claims["HC-101"])
    assert match.comparability == "comparable"
    assert {row.dimension for row in match.dimensions} == set(Dimension)


def test_unsettled_liability_is_unknown_not_different(claims):
    new, old = claims["NEW-001"], claims["HC-101"]
    rows = {row.dimension: row for row in compare(new, old).dimensions}
    assert rows[Dimension.LIABILITY].verdict is Verdict.UNKNOWN

    settled = new.attributes.model_copy(update={"liability_context": LiabilityContext.INSURED})
    match = compare(new, old, settled)
    assert match.comparability == "near_match"


def test_the_outcome_is_only_ever_context(claims):
    for old in ("HC-101", "HC-102", "HC-104"):
        rows = {row.dimension: row for row in compare(claims["NEW-001"], claims[old]).dimensions}
        assert rows[Dimension.OUTCOME].verdict is Verdict.CONTEXT
        assert rows[Dimension.OUTCOME].new_value == "Not decided"


def test_unsupported_statements_are_removed(claims):
    new, old = claims["NEW-001"], claims["HC-101"]
    match = compare(new, old)
    before = len(match.similarities)

    def add(text, citations):
        match.similarities.append(
            Statement(dimension="incident", text=text, citations=citations, origin="llm")
        )

    add("Both happened in the rain.", ["HC-101", "MADE-UP-1"])
    add("Both drivers were texting.", ["MADE-UP-2"])
    add("Another claim says the same.", ["IN-104"])
    add("The new claim should be approved.", ["IN-101"])

    match, checked, removed = validate_match(match, new, old)
    assert removed == 3
    assert checked == before + 4 + len(match.differences)
    assert match.similarities[-1].text == "Both happened in the rain."
    assert match.similarities[-1].citations == ["HC-101"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("The claim should be denied.", True),
        ("The insurer will likely settle.", False),
        ("The insurer will settle.", True),
        ("This loss is covered.", True),
        ("The claim was denied after review.", False),
        ("Request traffic camera footage.", False),
    ],
)
def test_decision_language(text, expected):
    assert makes_decision(text) is expected


def test_conflicting_sources_are_reported_with_every_version(claims):
    claim = claims["HC-104"]
    found = {item.fact: item for item in find_contradictions(claim, claim.attributes)}
    assert set(found) == {"incident_date", "signal_for_insured"}
    assert found["incident_date"].values == {
        "2025-08-12": ["HC-104", "EV-104-1"],
        "2025-08-14": ["IN-104"],
    }


def test_other_demo_claims_have_no_conflicts(claims):
    for claim_id, claim in claims.items():
        if claim_id != "HC-104":
            assert find_contradictions(claim, claim.attributes) == [], claim_id


def test_declared_vehicle_use_is_checked_against_sources(claims):
    claim = claims["HC-102"]
    declared = claim.attributes.model_copy(update={"vehicle_use": VehicleUse.PERSONAL})
    assert [item.fact for item in find_contradictions(claim, declared)] == ["vehicle_use"]


def test_incomplete_history_is_flagged(claims):
    items = {gap.item for gap in find_gaps_in_history(claims["HC-108"])}
    assert items == {"policy_document", "vehicle_photographs"}


def test_steps_already_done_are_not_suggested(claims):
    attributes = claims["NEW-001"].attributes.model_copy(deep=True)
    history = [claims["HC-101"], claims["HC-104"]]
    plan = {item.code: item for item in plan_investigation(attributes, history, [], [])}
    footage = plan["obtain_traffic_camera_footage"]
    assert footage.citations == ["IN-101", "IN-104"]
    assert footage.priority == "high"

    attributes.evidence_available.append("traffic_camera_footage")
    plan = {item.code for item in plan_investigation(attributes, history, [], [])}
    assert "obtain_traffic_camera_footage" not in plan


def test_masking():
    text = (
        "Rowan Castellane, rowan@example.com, 555-010-1234, VIN 1HGCM82633A004352, "
        "policy PA-0000901, lost on 2026-12-14."
    )
    masked = mask_sensitive(text, "Rowan Castellane (fictional)")
    assert (
        masked == "[name], [email], [phone], VIN [vin], policy [policy number], lost on 2026-12-14."
    )
