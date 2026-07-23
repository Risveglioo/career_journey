from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


class ExperienceYears(BaseModel):
    min: int | None = Field(default=None, ge=0)
    max: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_range(self) -> "ExperienceYears":
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("minimum experience cannot exceed maximum experience")
        return self


class SkillMention(BaseModel):
    name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    requirement: Literal["required", "preferred", "unknown"] = "unknown"


class JobSample(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    company: str | None = None
    city: str | None = None
    source: str = Field(min_length=1)
    source_url: HttpUrl | None = None
    collected_at: date
    experience_years: ExperienceYears | None = None
    skills: list[SkillMention] = Field(default_factory=list)
    raw_text: str = Field(min_length=1)
    raw_text_hash: str | None = None

