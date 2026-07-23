import unittest
from datetime import date

from career_os_bridge.schemas.job import JobSample, SkillMention
from career_os_bridge.services.career_analysis import build_skill_map
from career_os_bridge.services.jd_import import deduplicate_jobs, hash_jd_text
from career_os_bridge.services.skill_normalization import SkillNormalizer


class JobPipelineTests(unittest.TestCase):
    def test_hash_ignores_insignificant_whitespace(self) -> None:
        first = hash_jd_text("Python  API testing\nCI/CD")
        second = hash_jd_text(" Python API testing  CI/CD ")

        self.assertEqual(first, second)

    def test_deduplicate_jobs_keeps_first_occurrence(self) -> None:
        first = self._job("jd-1", "Python API testing")
        duplicate = self._job("jd-2", " Python   API testing ")
        unique = self._job("jd-3", "Playwright UI testing")

        result = deduplicate_jobs([first, duplicate, unique])

        self.assertEqual([job.id for job in result], ["jd-1", "jd-3"])

    def test_normalizer_maps_aliases_case_insensitively(self) -> None:
        normalizer = SkillNormalizer(
            {
                "API Testing": ["接口测试", "api test"],
                "LLM Evaluation": ["大模型评测", "llm测试"],
            }
        )

        self.assertEqual(normalizer.normalize("接口测试"), "API Testing")
        self.assertEqual(normalizer.normalize("API TEST"), "API Testing")
        self.assertEqual(normalizer.normalize("未知技能"), "未知技能")

    def test_skill_map_uses_job_coverage_not_raw_mention_count(self) -> None:
        jobs = [
            self._job_with_skills(
                "jd-1",
                [
                    SkillMention(name="Python", category="programming"),
                    SkillMention(name="python", category="programming"),
                    SkillMention(name="接口测试", category="testing"),
                ],
            ),
            self._job_with_skills(
                "jd-2",
                [SkillMention(name="Python", category="programming")],
            ),
        ]
        normalizer = SkillNormalizer({"Python": [], "API Testing": ["接口测试"]})

        skill_map = build_skill_map(jobs, normalizer)

        by_name = {skill.name: skill for skill in skill_map}
        self.assertEqual(by_name["Python"].job_coverage, 1.0)
        self.assertEqual(by_name["Python"].evidence_sources, ["jd-1", "jd-2"])
        self.assertEqual(by_name["Python"].priority, "high")
        self.assertEqual(by_name["API Testing"].job_coverage, 0.5)
        self.assertEqual(by_name["API Testing"].priority, "medium")

    @staticmethod
    def _job(job_id: str, raw_text: str) -> JobSample:
        return JobSample(
            id=job_id,
            title="测试开发工程师",
            city="上海",
            source="manual",
            collected_at=date(2026, 7, 16),
            raw_text=raw_text,
        )

    @classmethod
    def _job_with_skills(
        cls, job_id: str, skills: list[SkillMention]
    ) -> JobSample:
        job = cls._job(job_id, job_id)
        return job.model_copy(update={"skills": skills})


if __name__ == "__main__":
    unittest.main()

