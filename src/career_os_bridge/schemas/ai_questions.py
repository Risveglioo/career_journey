from typing import Literal

from pydantic import BaseModel, Field


class AIQuestionOption(BaseModel):
    """One selectable option for a multi-choice / single-choice question."""

    value: str = Field(min_length=1)
    label: str = Field(min_length=1)


class AIQuestionItem(BaseModel):
    """A single AI-generated scenario question for one skill."""

    skill_id: str = Field(min_length=1)
    question: str = Field(min_length=1, max_length=2000)
    question_type: Literal["choice", "multi_choice", "text"] = "choice"
    options: list[AIQuestionOption] | None = None
    help_text: str | None = None


class AIGeneratedQuestions(BaseModel):
    """Collection of AI-generated questions for all assessed skills."""

    questions: list[AIQuestionItem] = Field(min_length=1)
