from pydantic import BaseModel, Field, model_validator

from career_os_bridge.schemas.roadmap import LearningTask


class RoadmapStage(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    weeks: list[int] = Field(min_length=1)
    skills: list[str] = Field(min_length=1, max_length=5)
    tasks: list[LearningTask] = Field(min_length=1)


class GeneratedRoadmap(BaseModel):
    version: str = Field(min_length=1)
    total_weeks: int = Field(ge=8, le=12)
    stages: list[RoadmapStage] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_weeks(self) -> "GeneratedRoadmap":
        weeks = [week for stage in self.stages for week in stage.weeks]
        if any(week < 1 or week > self.total_weeks for week in weeks):
            raise ValueError("stage weeks must fit inside the roadmap duration")
        if len(weeks) != len(set(weeks)):
            raise ValueError("roadmap weeks cannot overlap")
        return self

    def total_estimated_hours(self) -> float:
        return sum(
            task.estimated_hours
            for stage in self.stages
            for task in stage.tasks
        )
