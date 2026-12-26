from datetime import date

from pydantic import BaseModel, Field


class DayCount(BaseModel):
    day: date
    analyses: int


class StepTime(BaseModel):
    step: str
    average_ms: float


class Insights(BaseModel):
    """How the platform is being used, over the claims that the user may see."""

    days: int
    open_claims: int
    resolved_claims: int
    not_analyzed: int
    awaiting_review: int = Field(description="Open claims whose latest analysis has no review")
    out_of_date: int = Field(description="Open claims that changed after their latest analysis")

    analyses: int
    by_status: dict[str, int]
    by_review: dict[str, int]
    per_day: list[DayCount]

    median_ms: float | None
    slowest_ms: float | None = Field(description="95 of 100 analyses were at least this fast")
    steps: list[StepTime]
    llm_calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    statements_checked: int
    statements_removed: int
