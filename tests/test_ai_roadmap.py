import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from career_os_bridge.schemas.ai_roadmap import GeneratedRoadmap, RoadmapStage
from career_os_bridge.schemas.roadmap import LearningTask
from career_os_bridge.services.roadmap_versioning import save_versioned_roadmap


def task(task_id: str) -> LearningTask:
    return LearningTask(
        id=task_id, title=task_id, skills=["skill-python"], estimated_hours=4,
        learning_steps=["实现功能"], deliverables=["代码仓库"],
        acceptance=["tests pass"], evidence_note=f"Projects/{task_id}.md",
    )


class AIRoadmapTests(unittest.TestCase):
    def test_task_normalizes_single_acceptance_string(self) -> None:
        result = LearningTask.model_validate({
            "id":"t1", "title":"任务", "skills":["Python"],
            "estimated_hours":4, "acceptance":"测试全部通过",
            "learning_steps":["实现功能"], "deliverables":["代码仓库"],
            "evidence_note":"Projects/t1.md",
        })
        self.assertEqual(result.acceptance, ["测试全部通过"])

    def test_roadmap_requires_eight_to_twelve_weeks(self) -> None:
        with self.assertRaises(ValidationError):
            GeneratedRoadmap(version="0.1.0", total_weeks=6, stages=[RoadmapStage(id="s1", title="base", weeks=[1], skills=["skill-python"], tasks=[task("t1")])])

    def test_stage_limits_focus_skills(self) -> None:
        with self.assertRaises(ValidationError):
            RoadmapStage(id="s1", title="base", weeks=[1], skills=[f"s{i}" for i in range(6)], tasks=[task("t1")])

    def test_saves_previous_roadmap_before_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            current = root / "Current-Roadmap.json"
            history = root / "History"
            current.write_text('{"version":"0.1.0"}', encoding="utf-8")

            saved = save_versioned_roadmap(current, history, '{"version":"0.1.1"}', "0.1.0")

            self.assertEqual(saved.read_text(encoding="utf-8"), '{"version":"0.1.0"}')
            self.assertEqual(current.read_text(encoding="utf-8"), '{"version":"0.1.1"}')


if __name__ == "__main__":
    unittest.main()
