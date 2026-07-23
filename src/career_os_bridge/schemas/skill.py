from typing import Literal

from pydantic import BaseModel, Field


class TargetSkill(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)
    category: str = Field(min_length=1)
    target_level: int = Field(default=3, ge=0, le=5)
    priority: Literal["high", "medium", "low"]
    job_coverage: float = Field(ge=0, le=1)
    prerequisites: list[str] = Field(default_factory=list)
    evidence_sources: list[str] = Field(default_factory=list)

