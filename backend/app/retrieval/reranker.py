"""Scores how relevant a historical claim is to a new claim.

Relevance only measures how alike two claims are as events. Coverage, liability and
outcome are left out on purpose: they are compared later and never raise the score.
"""

from typing import Protocol

from pydantic import BaseModel, Field

from app.schemas.claims import (
    ClaimAttributes,
    ClaimRecord,
    DamageCategory,
    IncidentContext,
    LossType,
    Severity,
)
from app.services.llm import LLMClient, LLMUsage
from app.services.masking import mask_sensitive
from app.services.untrusted import as_data, without_instructions

WEIGHTS = {
    "incident_context": 0.30,
    "loss_type": 0.20,
    "damage_category": 0.20,
    "severity": 0.05,
    "text": 0.25,
}

# Values that differ but describe related events earn partial credit.
RELATED_CREDIT = 0.4
RELATED_VALUES = [
    {
        IncidentContext.INTERSECTION,
        IncidentContext.REAR_END,
        IncidentContext.LANE_CHANGE,
        IncidentContext.PARKED,
    },
    {DamageCategory.FRONT_END, DamageCategory.REAR_END, DamageCategory.SIDE_IMPACT},
]
UNMATCHABLE = {"unknown", "other"}
_SEVERITY_ORDER = [Severity.MINOR, Severity.MODERATE, Severity.SEVERE]


def similarity(new: str, historical: str) -> float:
    """1 for a match, partial credit for related values, 0 otherwise.

    Unknown never counts as a match, so a vague claim gets weaker matches, not false ones.
    """
    if new in UNMATCHABLE or historical in UNMATCHABLE:
        return 0.0
    if new == historical:
        return 1.0
    if any(new in group and historical in group for group in RELATED_VALUES):
        return RELATED_CREDIT
    return 0.0


def severity_similarity(new: Severity, historical: Severity) -> float:
    if Severity.UNKNOWN in (new, historical):
        return 0.0
    return 1 - abs(_SEVERITY_ORDER.index(new) - _SEVERITY_ORDER.index(historical)) / 2


def structured_scores(
    new: ClaimAttributes, historical: ClaimAttributes, semantic: float, keyword: float
) -> dict[str, float]:
    """Each part of the relevance score, from 0 to 1 before weighting."""
    return {
        "incident_context": similarity(new.incident_context, historical.incident_context),
        "loss_type": similarity(new.loss_type, historical.loss_type)
        if new.loss_type is not LossType.UNKNOWN
        else 0.0,
        "damage_category": similarity(new.damage_category, historical.damage_category),
        "severity": severity_similarity(new.severity, historical.severity),
        "text": max(0.0, min(1.0, (semantic + keyword) / 2)),
    }


def weighted_score(scores: dict[str, float]) -> float:
    return sum(WEIGHTS[name] * scores[name] for name in WEIGHTS)


class RelevanceJudgement(BaseModel):
    claim_id: str
    relevance: float = Field(description="0 is unrelated, 1 is the same kind of event")


class RelevanceJudgements(BaseModel):
    judgements: list[RelevanceJudgement]


class ContextualReranker(Protocol):
    def score(self, new: ClaimRecord, candidates: list[ClaimRecord]) -> dict[str, float]: ...


class LLMReranker:
    """Asks the model how alike the incidents are. Blended with the structured score."""

    BLEND = 0.3

    def __init__(self, llm: LLMClient, usage: LLMUsage):
        self.llm = llm
        self.usage = usage

    def score(self, new: ClaimRecord, candidates: list[ClaimRecord]) -> dict[str, float]:
        def describe(claim: ClaimRecord) -> str:
            body = mask_sensitive(
                without_instructions(f"{claim.description} {claim.damage_description}"),
                claim.claimant_name,
            )
            return f'<claim id="{claim.claim_id}">{as_data(body)}</claim>'

        prompt = "\n".join(
            [
                "Rate how alike each historical incident is to the new incident, from 0 to 1.",
                "Judge the circumstances and damage only. Ignore how the claims were resolved.",
                "New incident:",
                describe(new),
                "Historical incidents:",
                *(describe(candidate) for candidate in candidates),
            ]
        )
        answer = self.llm.generate("rerank", prompt, RelevanceJudgements, self.usage)
        known = {candidate.claim_id for candidate in candidates}
        return {
            item.claim_id: max(0.0, min(1.0, item.relevance))
            for item in answer.judgements
            if item.claim_id in known
        }
