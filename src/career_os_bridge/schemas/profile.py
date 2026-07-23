from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


class Evidence(BaseModel):
    """A verifiable source supporting a learner's skill assessment."""

    type: Literal["project", "quiz", "work_case", "code", "review", "ai_question"]
    title: str | None = None
    uri: HttpUrl | str | None = None
    score: float | None = Field(default=None, ge=0, le=100)


class SkillProfile(BaseModel):
    """Current learner level and evidence for one target skill."""

    skill_id: str = Field(min_length=1)
    current_level: int = Field(ge=0, le=5)
    target_level: int = Field(ge=0, le=5)
    confidence: float = Field(ge=0, le=1)
    last_assessed_at: date
    evidence: list[Evidence] = Field(default_factory=list)

    @model_validator(mode="after")
    def cap_unsupported_confidence(self) -> "SkillProfile":
        if not self.evidence and self.confidence > 0.5:
            self.confidence = 0.5
        return self

    @property
    def gap(self) -> int:
        return max(self.target_level - self.current_level, 0)

