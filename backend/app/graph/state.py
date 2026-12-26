"""Data passed between workflow steps."""

from dataclasses import dataclass, field
from operator import add
from typing import Annotated, TypedDict

from sqlalchemy.orm import Session

from app.agents.retrieval_agent import Candidate
from app.core.access import AccessScope
from app.core.config import Settings
from app.schemas.analysis import (
    AnalysisResult,
    Contradiction,
    HistoricalMatch,
    InformationGap,
    Recommendation,
    RetrievalStatus,
)
from app.schemas.claims import ClaimAttributes, ClaimRecord
from app.services.embeddings import Embedder
from app.services.llm import LLMClient, LLMUsage


class AnalysisState(TypedDict, total=False):
    claim: ClaimRecord
    attributes: ClaimAttributes
    attribute_origins: dict[str, str]
    candidates: list[Candidate]
    selected: list[Candidate]
    set_aside: list[Candidate]
    status: RetrievalStatus
    matches: list[HistoricalMatch]
    contradictions: list[Contradiction]
    gaps: list[InformationGap]
    recommendations: list[Recommendation]
    # Steps append to these lists instead of replacing them.
    uncertainties: Annotated[list[str], add]
    review_reasons: Annotated[list[str], add]
    warnings: Annotated[list[str], add]
    result: AnalysisResult


@dataclass
class RunContext:
    """Services and counters for one run."""

    session: Session
    scope: AccessScope
    settings: Settings
    embedder: Embedder
    llm: LLMClient | None
    usage: LLMUsage = field(default_factory=LLMUsage)
    node_ms: dict[str, float] = field(default_factory=dict)
    statements_checked: int = 0
    statements_removed: int = 0
