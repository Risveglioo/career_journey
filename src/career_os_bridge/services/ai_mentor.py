from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.schemas.mentor import MentorReviewResult


class AIMentor:
    def __init__(self, llm: StructuredLLMClient) -> None:
        self.llm = llm

    def review(
        self, tasks: list[dict], learning_logs: list[dict], blocked_task_ids: list[str]
    ) -> MentorReviewResult:
        result = self.llm.generate_structured(
            task=(
                "Review the learning week. Recommend changes only for todo tasks. "
                "Do not modify records. Give at most five next-week priorities and "
                "always require user confirmation for roadmap changes."
            ),
            input_data={
                "tasks": tasks,
                "learning_logs": learning_logs,
                "blocked_task_ids": blocked_task_ids,
            },
            output_schema=MentorReviewResult,
        )
        todo_ids = {task["id"] for task in tasks if task.get("status") == "todo"}
        invalid = [item.task_id for item in result.recommendations if item.task_id not in todo_ids]
        if invalid:
            raise ValueError("mentor recommendations may target only unstarted todo tasks")
        result.requires_confirmation = True
        return result
