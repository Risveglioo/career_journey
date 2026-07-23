from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


LearningMode = Literal["theory_first", "project_driven", "hybrid", "verification_first"]


class SkillDiagnosis(BaseModel):
    skill_id: str = Field(min_length=1)
    current_level: int = Field(ge=0, le=5)
    target_level: int = Field(ge=0, le=5)
    confidence: float = Field(ge=0, le=1)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    misconceptions: list[str] = Field(default_factory=list)
    learning_mode: LearningMode
    learning_mode_reason: str = Field(min_length=1)
    verification_needed: list[str] = Field(default_factory=list)
    priority: int = Field(ge=1)


class AssessmentAnalysis(BaseModel):
    assessed_at: date
    summary: str = Field(min_length=1)
    skills: list[SkillDiagnosis] = Field(min_length=1)
