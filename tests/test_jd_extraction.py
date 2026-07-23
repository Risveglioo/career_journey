import unittest
from datetime import date

from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.services.jd_extraction import JDExtractionService, RawJobInput
from career_os_bridge.services.jd_import import hash_jd_text


class FakeProvider:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.task = ""
        self.input_data = {}

    def generate(self, task: str, input_data: dict) -> object:
        self.task = task
        self.input_data = input_data
        return self.response


class JDExtractionTests(unittest.TestCase):
    def test_extracts_structured_job_and_preserves_traceability(self) -> None:
        provider = FakeProvider(
            {
                "experience_years": {"min": 3, "max": 5},
                "skills": [
                    {
                        "name": "Python",
                        "category": "programming",
                        "requirement": "required",
                    },
                    {
                        "name": "LLM evaluation",
                        "category": "ai_testing",
                        "requirement": "preferred",
                    },
                ],
                "education": "本科",
                "responsibilities": ["构建自动化测试平台"],
            }
        )
        service = JDExtractionService(StructuredLLMClient(provider))
        raw = RawJobInput(
            id="jd-1",
            title="AI测试工程师",
            company="Example",
            city="上海",
            source="manual",
            collected_at=date(2026, 7, 17),
            raw_text="负责 Python 测试和大模型评测。",
        )

        result = service.extract(raw)

        self.assertEqual(result.job.id, "jd-1")
        self.assertEqual(result.job.skills[1].name, "LLM evaluation")
        self.assertEqual(result.job.raw_text_hash, hash_jd_text(raw.raw_text))
        self.assertEqual(result.education, "本科")
        self.assertEqual(result.responsibilities, ["构建自动化测试平台"])
        self.assertNotIn("company", provider.input_data)
        self.assertEqual(provider.input_data["raw_text"], raw.raw_text)

    def test_rejects_empty_raw_text_before_calling_ai(self) -> None:
        provider = FakeProvider({})
        service = JDExtractionService(StructuredLLMClient(provider))

        with self.assertRaises(ValueError):
            RawJobInput(
                id="jd-1",
                title="测试工程师",
                source="manual",
                collected_at=date(2026, 7, 17),
                raw_text=" ",
            )


if __name__ == "__main__":
    unittest.main()
