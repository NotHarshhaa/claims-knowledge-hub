"""Suggests next investigation steps, each with a reason and a source."""

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel

from app.agents.comparison_agent import render_for_prompt
from app.agents.evidence_validator import FACT_LABELS, makes_decision
from app.agents.wording import label, with_article
from app.schemas.analysis import Contradiction, HistoricalMatch, InformationGap, Recommendation
from app.schemas.claims import ClaimAttributes, ClaimRecord, EvidenceType, VehicleUse
from app.services.llm import LLMClient, LLMUsage


def _lacks(evidence: EvidenceType) -> Callable[[ClaimAttributes], bool]:
    return lambda attributes: evidence not in attributes.evidence_available


@dataclass(frozen=True)
class Step:
    action: str
    is_needed: Callable[[ClaimAttributes], bool]
    # The gap this step would close, so the same step is not suggested twice.
    closes: str | None = None
    urgent: bool = False


STEPS = {
    "obtain_traffic_camera_footage": Step(
        "Request traffic camera footage for the time and place of loss",
        _lacks(EvidenceType.TRAFFIC_CAMERA_FOOTAGE),
        closes=EvidenceType.TRAFFIC_CAMERA_FOOTAGE,
        urgent=True,
    ),
    "obtain_dashcam_footage": Step(
        "Ask both drivers for dashcam footage",
        _lacks(EvidenceType.DASHCAM_FOOTAGE),
        closes=EvidenceType.DASHCAM_FOOTAGE,
        urgent=True,
    ),
    "interview_independent_witness": Step(
        "Find independent witnesses and take their statements",
        _lacks(EvidenceType.WITNESS_STATEMENT),
        closes=EvidenceType.WITNESS_STATEMENT,
    ),
    "verify_vehicle_use": Step(
        "Confirm how the vehicle was being used at the time of loss",
        lambda attributes: attributes.vehicle_use is VehicleUse.UNKNOWN,
        closes="vehicle_use",
        urgent=True,
    ),
    "review_policy_exclusions": Step(
        "Check the full policy wording for exclusions and endorsements", lambda _: True
    ),
    "reconcile_witness_statements": Step(
        "Compare the witness statements with the physical evidence",
        lambda attributes: EvidenceType.WITNESS_STATEMENT in attributes.evidence_available,
    ),
    "inspect_for_prior_damage": Step(
        "Check whether any of the damage is older than the reported loss", lambda _: True
    ),
    "obtain_contractor_cause_report": Step(
        "Get a contractor's report on the cause and age of the damage",
        _lacks(EvidenceType.CONTRACTOR_REPORT),
        closes=EvidenceType.CONTRACTOR_REPORT,
    ),
    "obtain_fire_service_report": Step(
        "Request the fire service incident report",
        _lacks(EvidenceType.FIRE_REPORT),
        closes=EvidenceType.FIRE_REPORT,
    ),
    "obtain_weather_records": Step(
        "Get weather records for the time and place of loss",
        _lacks(EvidenceType.WEATHER_REPORT),
        closes=EvidenceType.WEATHER_REPORT,
    ),
}

_GAP_ACTIONS = {
    "loss_type": "Clarify what type of loss occurred",
    "damage_category": "Clarify which parts were damaged",
    "incident_context": "Clarify how the loss happened",
    "coverage_context": "Confirm that the policy was active on the date of loss",
    "vehicle_use": "Confirm how the vehicle was being used at the time of loss",
    EvidenceType.POLICY_DOCUMENT: "Add the policy schedule to the file",
    EvidenceType.VEHICLE_PHOTOGRAPHS: "Request photographs of the vehicle damage",
    EvidenceType.PROPERTY_PHOTOGRAPHS: "Request photographs of the damage",
    EvidenceType.WITNESS_STATEMENT: "Find independent witnesses and take their statements",
}


def plan_investigation(
    attributes: ClaimAttributes,
    matched_claims: list[ClaimRecord],
    contradictions: list[Contradiction],
    gaps: list[InformationGap],
) -> list[Recommendation]:
    """Build suggestions from conflicts, from what helped in past claims, and from gaps.

    `contradictions` and `gaps` are those of the new claim only.
    """
    plan = [
        Recommendation(
            code=f"resolve_{conflict.fact}",
            action="Resolve the conflicting "
            + FACT_LABELS.get(conflict.fact, label(conflict.fact)),
            rationale=conflict.description,
            basis="contradiction",
            priority="high",
            citations=sorted({ref for refs in conflict.values.values() for ref in refs}),
        )
        for conflict in contradictions
    ]

    learned: dict[str, list[tuple[ClaimRecord, str, str]]] = {}
    for claim in matched_claims:
        for item in claim.investigation_steps:
            step = STEPS.get(item.code)
            if step and step.is_needed(attributes) and item.source_ref in claim.citations:
                learned.setdefault(item.code, []).append((claim, item.finding, item.source_ref))
    for code, lessons in learned.items():
        plan.append(
            Recommendation(
                code=code,
                action=STEPS[code].action,
                rationale=" ".join(f"{claim.claim_id}: {finding}" for claim, finding, _ in lessons),
                basis="historical_evidence",
                priority="high" if STEPS[code].urgent else "normal",
                citations=[ref for _, _, ref in lessons],
            )
        )

    closed = {STEPS[code].closes for code in learned}
    plan += [
        Recommendation(
            code=f"provide_{gap.item}",
            action=_GAP_ACTIONS.get(gap.item, f"Obtain {with_article(label(gap.item))}"),
            rationale=gap.description,
            basis="information_gap",
            priority="normal",
            citations=[gap.claim_id],
        )
        for gap in gaps
        if gap.item not in closed
    ]
    return sorted(plan, key=lambda item: item.priority != "high")


def add_considerations(matches: list[HistoricalMatch], plan: list[Recommendation]) -> None:
    """List on each match the steps that its own sources support."""
    for match in matches:
        own = {match.claim_id, *match.evidence_references}
        match.investigation_considerations = [
            item.action for item in plan if own & set(item.citations)
        ]


class ExtraStep(BaseModel):
    action: str
    rationale: str
    citations: list[str]


class ExtraSteps(BaseModel):
    steps: list[ExtraStep]


def add_llm_steps(
    new: ClaimRecord,
    matched_claims: list[ClaimRecord],
    plan: list[Recommendation],
    llm: LLMClient,
    usage: LLMUsage,
) -> tuple[list[Recommendation], int, int]:
    """Ask the model for further steps. Returns the kept steps, and counts checked and removed."""
    prompt = "\n".join(
        [
            f"Suggest at most three further investigation steps for new claim {new.claim_id}.",
            "Base each step on something a cited source shows was useful or missing.",
            "Do not repeat these steps:",
            *(f"- {item.action}" for item in plan),
            "New claim:",
            render_for_prompt(new),
            "Relevant resolved claims:",
            *(render_for_prompt(claim) for claim in matched_claims),
        ]
    )
    answer = llm.generate("plan_investigation", prompt, ExtraSteps, usage)
    allowed = new.citations.union(*(claim.citations for claim in matched_claims))
    kept = []
    proposed = answer.steps[:3]
    for number, step in enumerate(proposed, start=1):
        citations = [ref for ref in dict.fromkeys(step.citations) if ref in allowed]
        if not citations or makes_decision(f"{step.action} {step.rationale}"):
            continue
        kept.append(
            Recommendation(
                code=f"suggested_{number}",
                action=step.action,
                rationale=step.rationale,
                basis="llm",
                priority="normal",
                citations=citations,
            )
        )
    return kept, len(proposed), len(proposed) - len(kept)
