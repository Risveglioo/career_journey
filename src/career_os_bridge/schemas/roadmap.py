from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TaskStatus(str, Enum):
    TODO = "todo"
    DOING = "doing"
    DONE = "done"
    BLOCKED = "blocked"


class LearningTask(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: TaskStatus = TaskStatus.TODO
    skills: list[str] = Field(min_length=1, max_length=5)
    estimated_hours: float = Field(gt=0)
    actual_hours: float = Field(default=0, ge=0)
    theory: list[str] = Field(default_factory=list)
    learning_mode: Literal[
        "theory_first", "project_driven", "hybrid", "verification_first"
    ] = "hybrid"
    learning_reason: str = Field(default="根据能力差距安排", min_length=1)
    objective: str = Field(default="完成任务并达到验收标准", min_length=1)
    learning_steps: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    practice_repo: str | None = None
    acceptance: list[str] = Field(min_length=1)
    remediation: str = Field(default="根据未通过的验收项进行定向补练", min_length=1)
    evidence_note: str = Field(min_length=1)

    @field_validator("acceptance", mode="before")
    @classmethod
    def normalize_acceptance(cls, value):
        if isinstance(value, str):
            return [value]
        return value


class RankedSkillGap(BaseModel):
    skill_id: str
    name: str
    gap: int = Field(gt=0)
    job_coverage: float = Field(ge=0, le=1)


class WeeklyReview(BaseModel):
    completion_rate: float = Field(ge=0, le=1)
    estimated_hours: float = Field(ge=0)
    actual_hours: float = Field(ge=0)
    blocked_task_ids: list[str] = Field(default_factory=list)
    adjustable_task_ids: list[str] = Field(default_factory=list)
