import unittest
from datetime import date

from pydantic import ValidationError

from career_os_bridge.schemas.profile import Evidence, SkillProfile


class SkillProfileTests(unittest.TestCase):
    def test_profile_without_evidence_caps_confidence_at_half(self) -> None:
        profile = SkillProfile(
            skill_id="skill-api-testing",
            current_level=2,
            target_level=4,
            confidence=0.9,
            last_assessed_at=date(2026, 7, 16),
        )

        self.assertEqual(profile.confidence, 0.5)

    def test_profile_with_evidence_keeps_declared_confidence(self) -> None:
        profile = SkillProfile(
            skill_id="skill-api-testing",
            current_level=2,
            target_level=4,
            confidence=0.8,
            last_assessed_at=date(2026, 7, 16),
            evidence=[Evidence(type="project", title="Pytest API demo")],
        )

        self.assertEqual(profile.confidence, 0.8)

    def test_skill_levels_must_be_between_zero_and_five(self) -> None:
        with self.assertRaises(ValidationError):
            SkillProfile(
                skill_id="skill-python",
                current_level=6,
                target_level=4,
                confidence=0.5,
                last_assessed_at=date(2026, 7, 16),
            )

    def test_gap_is_never_negative(self) -> None:
        profile = SkillProfile(
            skill_id="skill-python",
            current_level=4,
            target_level=3,
            confidence=0.7,
            last_assessed_at=date(2026, 7, 16),
            evidence=[Evidence(type="work_case", title="Framework design")],
        )

        self.assertEqual(profile.gap, 0)


if __name__ == "__main__":
    unittest.main()

