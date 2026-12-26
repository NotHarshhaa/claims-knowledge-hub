"""Usage figures, worked out from the saved analyses."""

import math
from collections import Counter, defaultdict
from datetime import UTC, datetime, time, timedelta
from statistics import fmean, median

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.access import AccessScope, visible_claims
from app.models import AnalysisRun, Claim
from app.models.tables import utcnow
from app.schemas.insights import DayCount, Insights, StepTime
from app.services.analysis_access import is_outdated, latest_visible_runs


def summarize_usage(session: Session, scope: AccessScope, days: int) -> Insights:
    today = utcnow().date()
    first_day = today - timedelta(days=days - 1)
    rows = session.execute(
        select(
            AnalysisRun.created_at,
            AnalysisRun.retrieval_status,
            AnalysisRun.review_decision,
            AnalysisRun.metrics,
        )
        .join(Claim)
        .where(
            visible_claims(scope),
            AnalysisRun.created_at >= datetime.combine(first_day, time.min, UTC),
        )
    ).all()

    per_day = Counter(row.created_at.date() for row in rows)
    latencies = sorted(row.metrics["latency_ms"] for row in rows)
    steps: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        for step, elapsed in row.metrics["node_ms"].items():
            steps[step].append(elapsed)

    def total(name: str) -> float:
        return sum(row.metrics[name] for row in rows)

    open_claims = session.scalars(
        select(Claim).where(Claim.kind == "new", visible_claims(scope))
    ).all()
    latest = latest_visible_runs(session, [claim.claim_id for claim in open_claims], scope)
    analyzed = [
        (claim, latest[claim.claim_id]) for claim in open_claims if claim.claim_id in latest
    ]
    return Insights(
        days=days,
        open_claims=len(open_claims),
        resolved_claims=session.scalar(
            select(func.count(Claim.claim_id)).where(
                Claim.kind == "historical", visible_claims(scope)
            )
        ),
        not_analyzed=len(open_claims) - len(analyzed),
        awaiting_review=sum(run.review_decision is None for _, run in analyzed),
        out_of_date=sum(is_outdated(run, claim) for claim, run in analyzed),
        analyses=len(rows),
        by_status=Counter(row.retrieval_status for row in rows),
        by_review=Counter(row.review_decision or "not_reviewed" for row in rows),
        per_day=[
            DayCount(day=day, analyses=per_day[day])
            for day in (first_day + timedelta(days=number) for number in range(days))
        ],
        median_ms=median(latencies) if latencies else None,
        slowest_ms=latencies[math.ceil(0.95 * len(latencies)) - 1] if latencies else None,
        steps=sorted(
            (StepTime(step=step, average_ms=round(fmean(ms), 1)) for step, ms in steps.items()),
            key=lambda item: -item.average_ms,
        ),
        llm_calls=total("llm_calls"),
        input_tokens=total("input_tokens"),
        output_tokens=total("output_tokens"),
        estimated_cost_usd=round(total("estimated_cost_usd"), 6),
        statements_checked=total("statements_checked"),
        statements_removed=total("statements_removed"),
    )
