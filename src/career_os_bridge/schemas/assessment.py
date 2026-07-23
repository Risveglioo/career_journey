from datetime import date

from pydantic import BaseModel, Field


class AssessmentAnswer(BaseModel):
    skill_id: str = Field(min_length=1)
    self_level: int = Field(ge=0, le=5)
    target_level: int = Field(ge=0, le=5)
    quiz_score: float | None = Field(default=None, ge=0, le=100)
    project_title: str | None = None
    project_uri: str | None = None
    project_independent: bool = False
    work_case_title: str | None = None
    assessed_at: date
