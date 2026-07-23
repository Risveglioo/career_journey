from typing import Literal

from pydantic import BaseModel, Field


class RouteRecommendation(BaseModel):
    task_id: str = Field(min_length=1)
    action: Literal["reduce_scope", "add_theory", "replace", "reschedule"]
    reason: str = Field(min_length=1)


class MentorReviewResult(BaseModel):
    summary: str = Field(min_length=1)
    completion_rate: float = Field(ge=0, le=1)
    time_variance_hours: float
    blocked_skills: list[str] = Field(default_factory=list)
    recommendations: list[RouteRecommendation] = Field(default_factory=list)
    next_week_priorities: list[str] = Field(default_factory=list, max_length=5)
    requires_confirmation: bool = True
