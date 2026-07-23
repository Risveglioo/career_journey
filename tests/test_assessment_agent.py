import json
import tempfile
import unittest
from pathlib import Path

from career_os_bridge.services.assessment_agent import build_questionnaire
from career_os_bridge.workflows.assessment_agent import confirm_assessment, start_assessment, submit_assessment
from career_os_bridge.schemas.ai_roadmap import GeneratedRoadmap, RoadmapStage
from career_os_bridge.schemas.roadmap import LearningTask


class AssessmentAgentTests(unittest.TestCase):
    def test_builds_chinese_questions_for_each_target_skill(self) -> None:
        questionnaire = build_questionnaire(
            [{"id":"skill-api", "name":"API Testing", "category":"testing", "target_level":3, "priority":"high", "job_coverage":1, "aliases":[], "prerequisites":[], "evidence_sources":["jd-1"]}],
            source_type="jd",
            source_label="AI 测试工程师",
        )
        self.assertEqual(questionnaire.status, "waiting_for_answers")
        self.assertEqual(questionnaire.sections[0].skill_id, "skill-api")
        self.assertIn("请评价", questionnaire.sections[0].questions[0].prompt)
        self.assertTrue(questionnaire.sections[0].questions[0].required)

    def test_start_writes_questionnaire_and_answer_template(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "skills.json"
            output = root / "assessment"
            source.write_text(json.dumps([{"id":"skill-api", "name":"API Testing", "category":"testing", "target_level":3, "priority":"high", "job_coverage":1, "aliases":[], "prerequisites":[], "evidence_sources":[]}]), encoding="utf-8")
            result = start_assessment(source, "jd", "目标岗位", output)
            self.assertEqual(result.status, "waiting_for_answers")
            self.assertTrue((output / "questionnaire.md").exists())
            answers = json.loads((output / "answers.json").read_text(encoding="utf-8"))
            self.assertEqual(answers[0]["skill_id"], "skill-api")
            self.assertIsNone(answers[0]["self_level"])

    def test_submit_rejects_unanswered_required_levels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            answers = root / "answers.json"
            answers.write_text('[{"skill_id":"skill-api","self_level":null}]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "尚未填写"):
                submit_assessment(answers, root/"skills.json", root, 8, 8, "v1", object())

    def test_submit_builds_profile_and_pending_roadmap(self) -> None:
        class Service:
            def build(self, **kwargs):
                task = LearningTask(id="t1", title="接口项目", skills=["API Testing"], estimated_hours=8, acceptance=["测试通过"], evidence_note="Projects/api.md")
                return GeneratedRoadmap(version=kwargs["version"], total_weeks=8, stages=[RoadmapStage(id="s1", title="接口测试", weeks=list(range(1,9)), skills=["API Testing"], tasks=[task])])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            answers, skills = root/"answers.json", root/"skills.json"
            answers.write_text(json.dumps([{"skill_id":"skill-api","self_level":2,"target_level":3,"quiz_score":70,"project_title":None,"project_uri":None,"project_independent":False,"work_case_title":None,"assessed_at":"2026-07-20"}]), encoding="utf-8")
            skills.write_text(json.dumps([{"id":"skill-api","name":"API Testing","category":"testing","target_level":3,"priority":"high","job_coverage":1,"aliases":[],"prerequisites":[],"evidence_sources":[]}]), encoding="utf-8")
            state = submit_assessment(answers, skills, root/"result", 8, 8, "v1", Service())
            self.assertEqual(state["status"], "roadmap_pending_confirmation")
            self.assertTrue((root/"result"/"learner-profile.json").exists())
            self.assertTrue((root/"result"/"pending-roadmap.json").exists())

    def test_confirmation_promotes_pending_roadmap_and_updates_state(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = root / "result"
            result.mkdir()
            (result/"pending-roadmap.json").write_text('{"version":"v2"}', encoding="utf-8")
            (result/"state.json").write_text('{"status":"roadmap_pending_confirmation"}', encoding="utf-8")
            current, history = root/"current.json", root/"history"
            current.write_text('{"version":"v1"}', encoding="utf-8")
            state = confirm_assessment(result, current, history)
            self.assertEqual(state["status"], "confirmed")
            self.assertEqual(json.loads(current.read_text(encoding="utf-8"))["version"], "v2")
            self.assertTrue((history/"roadmap-v1.json").exists())


if __name__ == "__main__":
    unittest.main()
