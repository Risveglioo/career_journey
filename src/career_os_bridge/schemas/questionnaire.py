from typing import Literal

from pydantic import BaseModel, Field


class QuestionnaireQuestion(BaseModel):
    id: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    answer_type: Literal["choice", "multi_choice"]
    options: list[dict[str, str]] | None = None
    required: bool = True
    help_text: str | None = None


class SkillQuestionSection(BaseModel):
    skill_id: str = Field(min_length=1)
    skill_name: str = Field(min_length=1)
    target_level: int = Field(ge=0, le=5)
    questions: list[QuestionnaireQuestion] = Field(min_length=1)


class CareerQuestionnaire(BaseModel):
    version: str = "1.0"
    source_type: Literal["jd", "repo"]
    source_label: str = Field(min_length=1)
    status: Literal["waiting_for_answers", "submitted", "profile_pending_confirmation"] = "waiting_for_answers"
    sections: list[SkillQuestionSection] = Field(min_length=1)
