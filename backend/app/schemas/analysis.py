"""The structured output of a claim analysis."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.claims import ClaimAttributes, Resolution


class RetrievalStatus(StrEnum):
    MATCHES_FOUND = "matches_found"
    WEAK_MATCHES = "weak_matches"
    NO_MATCH = "no_match"


class Relevance(StrEnum):
    HIGH = "high"
    LOW = "low"
    NONE = "none"


class Dimension(StrEnum):
    INCIDENT = "incident"
    DAMAGE = "damage"
    COVERAGE = "coverage"
    LIABILITY = "liability"
    EVIDENCE = "evidence"
    CHRONOLOGY = "chronology"
    OUTCOME = "outcome"


class Verdict(StrEnum):
    SIMILAR = "similar"
    PARTIAL = "partial"
    DIFFERENT = "different"
    UNKNOWN = "unknown"
    # Used for the outcome: shown as history, never scored against the new claim.
    CONTEXT = "context"


class Statement(BaseModel):
    """One sentence of explanation and the sources that support it."""

    dimension: Dimension
    text: str
    citations: list[str]
    material: bool = False
    origin: Literal["rule", "llm"] = "rule"


class DimensionComparison(BaseModel):
    dimension: Dimension
    verdict: Verdict
    new_value: str
    historical_value: str
    material: bool = False
    citations: list[str] = Field(default_factory=list)


class Contradiction(BaseModel):
    claim_id: str
    fact: str
    description: str
    values: dict[str, list[str]] = Field(description="Each value and the sources that state it")


class InformationGap(BaseModel):
    claim_id: str
    item: str
    description: str


class HistoricalMatch(BaseModel):
    claim_id: str
    title: str
    relevance: Relevance
    relevance_score: float
    score_breakdown: dict[str, float]
    comparability: Literal["comparable", "near_match", "limited"]
    dimensions: list[DimensionComparison]
    similarities: list[Statement]
    differences: list[Statement]
    evidence_references: list[str]
    investigation_considerations: list[str] = Field(default_factory=list)
    historical_outcome: Resolution | None


class ExcludedCandidate(BaseModel):
    claim_id: str
    title: str
    relevance_score: float
    reason: str


class Recommendation(BaseModel):
    code: str
    action: str
    rationale: str
    basis: Literal["historical_evidence", "information_gap", "contradiction", "llm"]
    priority: Literal["high", "normal"]
    citations: list[str]


class AnalysisResult(BaseModel):
    claim_id: str
    retrieval_status: RetrievalStatus
    summary: str
    attributes: ClaimAttributes
    attribute_origins: dict[str, Literal["provided", "extracted", "unknown"]]
    historical_matches: list[HistoricalMatch] = Field(default_factory=list)
    excluded_candidates: list[ExcludedCandidate] = Field(default_factory=list)
    contradictions: list[Contradiction] = Field(default_factory=list)
    information_gaps: list[InformationGap] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    review_reasons: list[str] = Field(default_factory=list)
    human_review_required: Literal[True] = True


class AnalysisMetrics(BaseModel):
    provider: str
    latency_ms: float
    node_ms: dict[str, float]
    llm_calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    statements_checked: int
    statements_removed: int


class ReviewDecision(StrEnum):
    ACCEPTED = "accepted"
    NEEDS_MORE_INFORMATION = "needs_more_information"
    REJECTED = "rejected"


class ReviewCreate(BaseModel):
    decision: ReviewDecision
    notes: str = Field(default="", max_length=4000)


class AnalysisSummary(BaseModel):
    id: str
    created_by: str
    created_at: datetime
    retrieval_status: RetrievalStatus
    review_decision: ReviewDecision | None
    reviewed_by: str | None


class AnalysisDetail(BaseModel):
    id: str
    claim_id: str
    created_by: str
    created_at: datetime
    is_outdated: bool = Field(description="The claim or its documents changed after this analysis")
    result: AnalysisResult
    metrics: AnalysisMetrics
    review_decision: ReviewDecision | None
    review_notes: str | None
    reviewed_by: str | None
    reviewed_at: datetime | None
