"""Decides which step runs next."""

from typing import Literal

from app.graph.state import AnalysisState
from app.schemas.analysis import RetrievalStatus


def route_by_relevance(
    state: AnalysisState,
) -> Literal["comparison_engine", "uncertainty_analysis", "no_match_response"]:
    match state["status"]:
        case RetrievalStatus.MATCHES_FOUND:
            return "comparison_engine"
        case RetrievalStatus.WEAK_MATCHES:
            return "uncertainty_analysis"
        case _:
            return "no_match_response"


def route_by_evidence(state: AnalysisState) -> Literal["human_review", "investigation_planner"]:
    return "human_review" if state["contradictions"] else "investigation_planner"
