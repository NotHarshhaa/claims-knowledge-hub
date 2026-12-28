"""Checks citations, finds conflicting sources and lists missing information."""

import re
from datetime import date

from app.agents.comparison_agent import finalize_match
from app.agents.wording import join, label
from app.schemas.analysis import Contradiction, HistoricalMatch, InformationGap, Statement
from app.schemas.claims import (
    ClaimAttributes,
    ClaimRecord,
    DamageCategory,
    EvidenceType,
    LineOfBusiness,
    LossType,
)

FACT_LABELS = {
    "incident_date": "date of loss",
    "signal_for_insured": "traffic signal facing the insured",
    "point_of_impact": "point of impact",
    "vehicle_use": "vehicle use",
    "cause": "cause of loss",
    "policy_status": "policy status",
}

_IMPACT_SIDE = {
    DamageCategory.FRONT_END: "front",
    DamageCategory.REAR_END: "rear",
    DamageCategory.SIDE_IMPACT: "side",
}

# Statements about history ("was denied") are fine. Statements about what should or will
# happen to a claim are decisions, and those belong to the adjuster.
_DECISION = re.compile(
    r"\b(should|will|must|shall|ought to|likely to|expected to)\s+(not\s+)?(be\s+)?"
    r"(approve|accept|den(y|ied)|decline|reject|pay|paid|settle|cover)\w*"
    r"|\b(is|are)\s+(not\s+)?(covered|liable|at fault|payable)\b"
    r"|\b(approve|accept|deny|decline|reject|pay|settle)\s+((this|the|that)\s+)?(new\s+)?"
    r"(claim|loss|[A-Z]{2,4}-\w+)\b",
    re.IGNORECASE,
)

_PHOTOS = {
    LineOfBusiness.AUTO: EvidenceType.VEHICLE_PHOTOGRAPHS,
    LineOfBusiness.PROPERTY: EvidenceType.PROPERTY_PHOTOGRAPHS,
    LineOfBusiness.MARINE: EvidenceType.PROPERTY_PHOTOGRAPHS,
}
_EXPECTED = {
    LossType.VEHICLE_COLLISION: [
        EvidenceType.INCIDENT_REPORT,
        EvidenceType.WITNESS_STATEMENT,
        EvidenceType.REPAIR_ESTIMATE,
    ],
    LossType.VEHICLE_THEFT: [EvidenceType.INCIDENT_REPORT],
    LossType.VANDALISM: [EvidenceType.INCIDENT_REPORT, EvidenceType.REPAIR_ESTIMATE],
    LossType.WEATHER_DAMAGE: [EvidenceType.WEATHER_REPORT, EvidenceType.REPAIR_ESTIMATE],
    LossType.WATER_DAMAGE: [EvidenceType.CONTRACTOR_REPORT, EvidenceType.REPAIR_ESTIMATE],
    LossType.FIRE_DAMAGE: [EvidenceType.FIRE_REPORT, EvidenceType.REPAIR_ESTIMATE],
    LossType.WATERCRAFT_DAMAGE: [EvidenceType.CONTRACTOR_REPORT, EvidenceType.REPAIR_ESTIMATE],
}


def _show(fact: str, value: str) -> str:
    if fact != "incident_date":
        return label(value)
    try:
        day = date.fromisoformat(value)
    except ValueError:  # Imported claims can hold dates in any form.
        return value
    return f"{day.day} {day:%b %Y}"


_REFERENCE = re.compile(r"\b[A-Z]{2,4}-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3})")


def makes_decision(text: str) -> bool:
    return bool(_DECISION.search(text))


def citable_text(*claims: ClaimRecord) -> dict[str, str]:
    """Everything that may be cited, and what each source says."""
    texts = {}
    for claim in claims:
        texts[claim.claim_id] = claim.model_dump_json(exclude={"sources"})
        for source in claim.sources:
            texts[source.ref] = source.model_dump_json()
    return texts


def _numbers(text: str) -> set[int]:
    return {int(digits) for digits in re.findall(r"\d+", _THOUSANDS.sub("", text))}


def invents_details(text: str, citations: list[str], evidence: dict[str, str]) -> bool:
    """Whether the text names a record, date or amount that its sources do not contain.

    Those are the mistakes a language model makes most easily and people check least.
    """
    if any(ref not in evidence for ref in _REFERENCE.findall(text)):
        return True
    cited = " ".join(evidence[ref] for ref in citations)
    return not _numbers(_REFERENCE.sub("", text)) <= _numbers(cited)


def is_supported(text: str, citations: list[str], evidence: dict[str, str]) -> bool:
    """Check a sentence written by the language model against the sources it cites."""
    return (
        bool(citations)
        and not makes_decision(text)
        and not invents_details(text, citations, evidence)
    )


def check_statements(
    statements: list[Statement], evidence: dict[str, str]
) -> tuple[list[Statement], int]:
    """Drop citations that do not exist, then drop statements left with no support.

    This cannot prove that a source means what the statement says, so an adjuster still
    needs to open it.
    """
    kept = []
    for statement in statements:
        citations = [ref for ref in dict.fromkeys(statement.citations) if ref in evidence]
        if not citations:
            continue
        if statement.origin == "llm" and not is_supported(statement.text, citations, evidence):
            continue
        kept.append(statement.model_copy(update={"citations": citations}))
    return kept, len(statements) - len(kept)


def validate_match(
    match: HistoricalMatch, new: ClaimRecord, old: ClaimRecord
) -> tuple[HistoricalMatch, int, int]:
    """Return the match with supported statements only, plus counts checked and removed."""
    evidence = citable_text(new, old)
    checked = len(match.similarities) + len(match.differences)
    match.similarities, removed_similar = check_statements(match.similarities, evidence)
    match.differences, removed_different = check_statements(match.differences, evidence)
    return finalize_match(match), checked, removed_similar + removed_different


def find_contradictions(claim: ClaimRecord, attributes: ClaimAttributes) -> list[Contradiction]:
    """Find facts on which the claim record and its sources disagree."""
    stated: dict[str, dict[str, list[str]]] = {}

    def note(fact: str, value: str, ref: str) -> None:
        refs = stated.setdefault(fact, {}).setdefault(value, [])
        if ref not in refs:
            refs.append(ref)

    note("incident_date", claim.incident_date.isoformat(), claim.claim_id)
    if attributes.vehicle_use not in ("unknown", "not_applicable"):
        note("vehicle_use", str(attributes.vehicle_use), claim.claim_id)
    if side := _IMPACT_SIDE.get(attributes.damage_category):
        note("point_of_impact", side, claim.claim_id)
    for source in claim.sources:
        for fact, value in source.facts.items():
            note(fact, value, source.ref)

    contradictions = []
    for fact, values in stated.items():
        if len(values) < 2:
            continue
        name = FACT_LABELS.get(fact, label(fact))
        versions = [f"{_show(fact, value)} ({join(refs)})" for value, refs in values.items()]
        contradictions.append(
            Contradiction(
                claim_id=claim.claim_id,
                fact=fact,
                description=f"{claim.claim_id} sources disagree on the {name}: {join(versions)}.",
                values=values,
            )
        )
    return contradictions


def find_gaps_in_new_claim(claim: ClaimRecord, attributes: ClaimAttributes) -> list[InformationGap]:
    expected = [
        _PHOTOS[claim.line_of_business],
        *_EXPECTED.get(attributes.loss_type, []),
        EvidenceType.POLICY_DOCUMENT,
    ]
    gaps = [
        InformationGap(
            claim_id=claim.claim_id,
            item=item,
            description=f"No {label(item).removesuffix('s')} on file.",
        )
        for item in expected
        if item not in attributes.evidence_available
    ]
    checks = {
        "loss_type": "The type of loss could not be identified.",
        "damage_category": "The type of damage could not be identified.",
        "incident_context": "The circumstances of the loss are unclear.",
        "coverage_context": "The policy status has not been confirmed.",
    }
    if claim.line_of_business is LineOfBusiness.AUTO:
        checks["vehicle_use"] = "How the vehicle was being used at the time is not recorded."
    gaps += [
        InformationGap(claim_id=claim.claim_id, item=name, description=description)
        for name, description in checks.items()
        if getattr(attributes, name) == "unknown"
    ]
    return gaps


def find_gaps_in_history(claim: ClaimRecord) -> list[InformationGap]:
    """Flag historical files that lack the basics, since conclusions from them are weaker."""
    available = set(claim.attributes.evidence_available)
    return [
        InformationGap(
            claim_id=claim.claim_id,
            item=item,
            description=f"The historical file for {claim.claim_id} has no "
            f"{label(item).removesuffix('s')}.",
        )
        for item in (_PHOTOS[claim.line_of_business], EvidenceType.POLICY_DOCUMENT)
        if item not in available
    ]
