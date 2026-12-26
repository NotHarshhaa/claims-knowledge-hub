from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DbSession, Scope, require_right
from app.schemas.insights import Insights
from app.services.insights import summarize_usage

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("")
def read_insights(
    session: DbSession, scope: Scope, days: Annotated[int, Query(ge=1, le=365)] = 30
) -> Insights:
    require_right(session, scope, scope.can_read_audit_log, "insights.view", "insights")
    return summarize_usage(session, scope, days)
