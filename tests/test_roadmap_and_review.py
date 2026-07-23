import unittest
from datetime import date

from pydantic import ValidationError

from career_os_bridge.schemas.profile import Evidence, SkillProfile
from career_os_bridge.schemas.roadmap import LearningTask, TaskStatus
from career_os_bridge.schemas.skill import TargetSkill
from career_os_bridge.services.mentor_review import build_weekly_review
from career_os_bridge.services.roadmap_builder import rank_skill_gaps


class RoadmapBuilderTests(unittest.TestCase):
    def test_ranks_prerequisite_before_dependent_skill(self) -> None:
        skills = [
            self._skill(
                "skill-api-testing", "API Testing", 0.8, ["skill-python"]
            ),
            self._skill("skill-python", "Python", 0.7),
        ]
        profiles = [
            self._profile("skill-api-testing", 1, 4),
            self._profile("skill-python", 2, 4),
        ]

        ranked = rank_skill_gaps(skills, profiles)

        self.assertEqual([item.skill_id for item in ranked], ["skill-python", "skill-api-testing"])

    def test_excludes_skills_with_no_gap(self) -> None:
        skills = [self._skill("skill-python", "Python", 1.0)]
        profiles = [self._profile("skill-python", 4, 3)]

        self.assertEqual(rank_skill_gaps(skills, profiles), [])

    def test_task_requires_acceptance_and_evidence_location(self) -> None:
        with self.assertRaises(ValidationError):
            LearningTask(
                id="task-1",
                title="Build API tests",
                skills=["skill-api-testing"],
                estimated_hours=8,
                acceptance=[],
                evidence_note="",
            )

    @staticmethod
    def _skill(
        skill_id: str,
        name: str,
        coverage: float,
        prerequisites: list[str] | None = None,
    ) -> TargetSkill:
        return TargetSkill(
            id=skill_id,
            name=name,
            category="testing",
            priority="high",
            job_coverage=coverage,
            prerequisites=prerequisites or [],
        )

    @staticmethod
    def _profile(skill_id: str, current: int, target: int) -> SkillProfile:
        return SkillProfile(
            skill_id=skill_id,
            current_level=current,
            target_level=target,
            confidence=0.8,
            last_assessed_at=date(2026, 7, 16),
            evidence=[Evidence(type="quiz", title="assessment", score=80)],
        )


class MentorReviewTests(unittest.TestCase):
    def test_review_calculates_completion_and_only_adjusts_todo_tasks(self) -> None:
        tasks = [
            self._task("done", TaskStatus.DONE, 4, 4),
            self._task("doing", TaskStatus.DOING, 4, 6),
            self._task("todo", TaskStatus.TODO, 4, 0),
        ]

        review = build_weekly_review(tasks, blocked_task_ids=["todo"])

        self.assertAlmostEqual(review.completion_rate, 1 / 3)
        self.assertEqual(review.estimated_hours, 12)
        self.assertEqual(review.actual_hours, 10)
        self.assertEqual(review.adjustable_task_ids, ["todo"])
        self.assertEqual(review.blocked_task_ids, ["todo"])

    @staticmethod
    def _task(
        task_id: str, status: TaskStatus, estimated: float, actual: float
    ) -> LearningTask:
        return LearningTask(
            id=task_id,
            title=task_id,
            status=status,
            skills=["skill-python"],
            estimated_hours=estimated,
            actual_hours=actual,
            acceptance=["tests pass"],
            evidence_note=f"Projects/{task_id}.md",
        )


if __name__ == "__main__":
    unittest.main()

