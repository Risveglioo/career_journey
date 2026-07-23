import json
import tempfile
import unittest
from pathlib import Path

from career_os_bridge.workflows.ai_career import (
    build_ai_roadmap_from_files,
    build_ai_weekly_review_from_files,
    extract_jobs_from_file,
)
from career_os_bridge.schemas.ai_roadmap import GeneratedRoadmap, RoadmapStage
from career_os_bridge.schemas.mentor import MentorReviewResult
from career_os_bridge.schemas.roadmap import LearningTask


class FakeExtractionService:
    def extract(self, raw):
        from career_os_bridge.services.jd_extraction import ExtractedJob
        from career_os_bridge.schemas.job import JobSample, SkillMention

        return ExtractedJob(
            job=JobSample(
                **raw.model_dump(),
                skills=[SkillMention(name="Python", category="programming")],
                raw_text_hash="digest",
            ),
            responsibilities=["测试"],
        )


class AIWorkflowTests(unittest.TestCase):
    def test_extracts_raw_jobs_and_writes_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "raw.json"
            output = root / "structured.json"
            source.write_text(
                json.dumps(
                    [
                        {
                            "id": "jd-1",
                            "title": "测试开发工程师",
                            "source": "manual",
                            "collected_at": "2026-07-17",
                            "raw_text": "需要 Python。",
                        }
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            count = extract_jobs_from_file(source, output, FakeExtractionService())

            self.assertEqual(count, 1)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["job"]["skills"][0]["name"], "Python")

    def test_builds_ai_roadmap_and_snapshots_previous_version(self) -> None:
        class RoadmapService:
            def build(self, **kwargs):
                task = LearningTask(id="t1", title="API project", skills=["Python"], estimated_hours=4, acceptance=["tests pass"], evidence_note="Projects/api.md")
                return GeneratedRoadmap(version=kwargs["version"], total_weeks=8, stages=[RoadmapStage(id="s1", title="Foundation", weeks=list(range(1, 9)), skills=["Python"], tasks=[task])])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skills, profiles, current, history = root/"skills.json", root/"profiles.json", root/"roadmap.json", root/"history"
            skills.write_text("[]", encoding="utf-8")
            profiles.write_text("[]", encoding="utf-8")
            current.write_text('{"version":"0.1.0"}', encoding="utf-8")
            result = build_ai_roadmap_from_files(skills, profiles, current, history, 8, 8, "0.2.0", RoadmapService())
            self.assertEqual(result.version, "0.2.0")
            self.assertTrue((history/"roadmap-0.1.0.json").exists())

    def test_ai_review_writes_pending_suggestions_without_changing_tasks(self) -> None:
        class MentorService:
            def review(self, tasks, learning_logs, blocked_task_ids):
                return MentorReviewResult(summary="Adjust scope", completion_rate=0.5, time_variance_hours=1, recommendations=[], next_week_priorities=["t1"], requires_confirmation=True)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tasks, logs, output = root/"tasks.json", root/"logs.json", root/"review.json"
            tasks.write_text('[{"id":"t1","status":"todo"}]', encoding="utf-8")
            logs.write_text("[]", encoding="utf-8")
            before = tasks.read_text(encoding="utf-8")
            result = build_ai_weekly_review_from_files(tasks, logs, output, [], MentorService())
            self.assertTrue(result.requires_confirmation)
            self.assertEqual(tasks.read_text(encoding="utf-8"), before)
            self.assertTrue(output.exists())


if __name__ == "__main__":
    unittest.main()
