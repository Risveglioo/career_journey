import json
import tempfile
import unittest
from pathlib import Path

from career_os_bridge.workflows.learning import (
    build_roadmap_from_files,
    build_weekly_review_from_file,
)


class LearningWorkflowTests(unittest.TestCase):
    def test_builds_dependency_ordered_roadmap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skills = root / "skills.json"
            profiles = root / "profiles.json"
            output = root / "roadmap.json"
            skills.write_text(json.dumps([
                {"id":"skill-api","name":"API Testing","category":"testing","priority":"high","job_coverage":0.9,"prerequisites":["skill-python"]},
                {"id":"skill-python","name":"Python","category":"programming","priority":"high","job_coverage":0.8}
            ]), encoding="utf-8")
            profiles.write_text(json.dumps([
                {"skill_id":"skill-api","current_level":1,"target_level":4,"confidence":0.5,"last_assessed_at":"2026-07-16"},
                {"skill_id":"skill-python","current_level":2,"target_level":4,"confidence":0.5,"last_assessed_at":"2026-07-16"}
            ]), encoding="utf-8")

            result = build_roadmap_from_files(skills, profiles, output)

            self.assertEqual([item["skill_id"] for item in result], ["skill-python", "skill-api"])
            self.assertTrue(output.exists())

    def test_builds_weekly_review_from_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tasks = root / "tasks.json"
            output = root / "review.json"
            tasks.write_text(json.dumps([
                {"id":"a","title":"a","status":"done","skills":["skill-python"],"estimated_hours":2,"actual_hours":2,"acceptance":["pass"],"evidence_note":"a.md"},
                {"id":"b","title":"b","status":"todo","skills":["skill-api"],"estimated_hours":3,"acceptance":["pass"],"evidence_note":"b.md"}
            ]), encoding="utf-8")

            review = build_weekly_review_from_file(tasks, ["b"], output)

            self.assertEqual(review["completion_rate"], 0.5)
            self.assertEqual(review["adjustable_task_ids"], ["b"])


if __name__ == "__main__":
    unittest.main()
