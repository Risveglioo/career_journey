import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from career_os_bridge.schemas.assessment import AssessmentAnswer
from career_os_bridge.services.skill_assessment import assess_skill
from career_os_bridge.workflows.assessment import build_profile_from_file


class SkillAssessmentTests(unittest.TestCase):
    def test_self_rating_without_evidence_is_low_confidence(self) -> None:
        result = assess_skill(
            AssessmentAnswer(
                skill_id="skill-python",
                self_level=4,
                target_level=5,
                assessed_at=date(2026, 7, 19),
            )
        )

        self.assertEqual(result.current_level, 4)
        self.assertEqual(result.confidence, 0.5)

    def test_quiz_caps_level_and_increases_confidence(self) -> None:
        result = assess_skill(
            AssessmentAnswer(
                skill_id="skill-python",
                self_level=5,
                target_level=5,
                quiz_score=62,
                assessed_at=date(2026, 7, 19),
            )
        )

        self.assertEqual(result.current_level, 3)
        self.assertEqual(result.confidence, 0.7)
        self.assertEqual(result.evidence[0].type, "quiz")

    def test_independent_project_supports_level_three(self) -> None:
        result = assess_skill(
            AssessmentAnswer(
                skill_id="skill-api-testing",
                self_level=2,
                target_level=4,
                project_title="API automation framework",
                project_uri="Projects/API.md",
                project_independent=True,
                assessed_at=date(2026, 7, 19),
            )
        )

        self.assertEqual(result.current_level, 3)
        self.assertGreaterEqual(result.confidence, 0.75)

    def test_profile_workflow_exports_valid_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "answers.json"
            output = root / "profile.json"
            source.write_text(
                json.dumps(
                    [
                        {
                            "skill_id": "skill-python",
                            "self_level": 3,
                            "target_level": 4,
                            "quiz_score": 82,
                            "assessed_at": "2026-07-19",
                        }
                    ]
                ),
                encoding="utf-8",
            )

            count = build_profile_from_file(source, output)

            self.assertEqual(count, 1)
            profile = json.loads(output.read_text(encoding="utf-8"))[0]
            self.assertEqual(profile["skill_id"], "skill-python")
            self.assertEqual(profile["current_level"], 4)


if __name__ == "__main__":
    unittest.main()
