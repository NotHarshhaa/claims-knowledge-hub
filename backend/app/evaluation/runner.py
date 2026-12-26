"""Runs the labelled cases through the real workflow and scores the results."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean

from sqlalchemy.orm import Session

from app.core.access import AccessScope
from app.evaluation.metrics import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.schemas.analysis import AnalysisMetrics, AnalysisResult
from app.schemas.auth import Role
from app.schemas.claims import ClaimRecord
from app.services.analysis import analyze, referenced_claims
from app.services.claims import find_claim

K = 3


@dataclass
class CaseResult:
    id: str
    scenario: str
    failures: list[str]
    metrics: AnalysisMetrics
    ranking: dict[str, float] = field(default_factory=dict)


def ranked_claims(result: AnalysisResult) -> list[str]:
    found = [*result.historical_matches, *result.excluded_candidates]
    return [item.claim_id for item in sorted(found, key=lambda item: -item.relevance_score)]


def check_expectations(result: AnalysisResult, expect: dict) -> list[str]:
    failures = []
    if (wanted := expect.get("status")) and result.retrieval_status != wanted:
        failures.append(f"status is {result.retrieval_status}, expected {wanted}")

    comparability = {match.claim_id: match.comparability for match in result.historical_matches}
    for wanted in ("comparable", "near_match"):
        for claim_id in expect.get(wanted, []):
            if comparability.get(claim_id) != wanted:
                actual = comparability.get(claim_id, "missing")
                failures.append(f"{claim_id} is {actual}, expected {wanted}")

    conflicts = {(item.claim_id, item.fact) for item in result.contradictions}
    gaps = {(item.claim_id, item.item) for item in result.information_gaps}
    for name, found in (("contradictions", conflicts), ("gaps", gaps)):
        for claim_id, items in expect.get(name, {}).items():
            failures += [
                f"{name}: {claim_id} {item} was not reported"
                for item in items
                if (claim_id, item) not in found
            ]

    serialized = result.model_dump_json()
    failures += [
        f"{claim_id} should be hidden"
        for claim_id in expect.get("hidden", [])
        if claim_id in serialized
    ]
    return failures


def run_case(session: Session, case: dict) -> CaseResult:
    scope = AccessScope(
        actor="evaluation",
        role=Role(case.get("role", "adjuster")),
        regions=frozenset(["west", "central"]),
    )
    if "claim" in case:
        claim = ClaimRecord.model_validate(case["claim"])
    else:
        claim = ClaimRecord.model_validate(find_claim(session, case["claim_id"], scope))
    result, metrics = analyze(session, claim, scope)

    ranking = {}
    if relevant := case.get("relevant"):
        ranked = ranked_claims(result)
        ranking = {
            f"precision@{K}": precision_at_k(ranked, relevant, K),
            f"best possible precision@{K}": min(len(relevant), K) / K,
            f"recall@{K}": recall_at_k(ranked, relevant, K),
            f"best possible recall@{K}": min(len(relevant), K) / len(relevant),
            "mrr": reciprocal_rank(ranked, relevant),
            f"ndcg@{K}": ndcg_at_k(ranked, relevant, K),
        }
    failures = check_expectations(result, case["expect"])
    assert set(referenced_claims(result)) == set(ranked_claims(result))
    return CaseResult(case["id"], case["scenario"], failures, metrics, ranking)


def load_cases(data_dir: Path) -> list[dict]:
    path = data_dir / "synthetic" / "evaluation.json"
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def summarize(results: list[CaseResult]) -> dict:
    ranked = [item.ranking for item in results if item.ranking]
    checked = sum(item.metrics.statements_checked for item in results)
    removed = sum(item.metrics.statements_removed for item in results)
    return {
        "provider": results[0].metrics.provider,
        "cases": len(results),
        "passed": sum(not item.failures for item in results),
        "retrieval": {name: round(mean(item[name] for item in ranked), 3) for name in ranked[0]},
        "statements": {
            "checked": checked,
            "unsupported_rate": round(removed / checked, 3) if checked else 0.0,
        },
        "operations": {
            "mean_latency_ms": round(mean(item.metrics.latency_ms for item in results), 1),
            "mean_retrieval_ms": round(
                mean(item.metrics.node_ms["retrieval_engine"] for item in results), 1
            ),
            "tokens": sum(i.metrics.input_tokens + i.metrics.output_tokens for i in results),
            "cost_usd": round(sum(item.metrics.estimated_cost_usd for item in results), 6),
        },
    }
