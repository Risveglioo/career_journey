from collections.abc import Iterable, Sequence

from career_os_bridge.schemas.roadmap import LearningTask, TaskStatus, WeeklyReview


def build_weekly_review(
    tasks: Sequence[LearningTask], blocked_task_ids: Iterable[str] = ()
) -> WeeklyReview:
    blocked = set(blocked_task_ids)
    total = len(tasks)
    completed = sum(task.status == TaskStatus.DONE for task in tasks)
    return WeeklyReview(
        completion_rate=completed / total if total else 0,
        estimated_hours=sum(task.estimated_hours for task in tasks),
        actual_hours=sum(task.actual_hours for task in tasks),
        blocked_task_ids=sorted(blocked),
        adjustable_task_ids=[
            task.id
            for task in tasks
            if task.status == TaskStatus.TODO and task.id in blocked
        ],
    )

