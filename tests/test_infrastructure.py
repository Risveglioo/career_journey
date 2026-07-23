import tempfile
import unittest
from pathlib import Path

from pydantic import BaseModel

from career_os_bridge.adapters.deepwiki import validate_public_github_url
from career_os_bridge.adapters.llm import StructuredLLMClient
from career_os_bridge.adapters.obsidian import ResilientNoteWriter
from career_os_bridge.services.cost_control import BudgetExceededError, CostTracker


class Answer(BaseModel):
    value: int


class FakeProvider:
    def __init__(self, responses: list[object]) -> None:
        self.responses = responses
        self.calls = 0
        self.requests = []

    def generate(self, task: str, input_data: dict) -> object:
        self.requests.append((task, input_data))
        response = self.responses[self.calls]
        self.calls += 1
        return response


class StructuredLLMTests(unittest.TestCase):
    def test_includes_json_schema_in_every_structured_request(self) -> None:
        provider = FakeProvider([{"value": 3}])

        StructuredLLMClient(provider).generate_structured("extract", {}, Answer)

        task, payload = provider.requests[0]
        self.assertIn("严格返回", task)
        self.assertEqual(payload["output_schema"]["required"], ["value"])

    def test_repairs_invalid_output_at_most_twice(self) -> None:
        provider = FakeProvider([{"bad": 1}, {"also_bad": 2}, {"value": 3}])

        result = StructuredLLMClient(provider).generate_structured(
            "extract", {}, Answer
        )

        self.assertEqual(result.value, 3)
        self.assertEqual(provider.calls, 3)

    def test_raises_after_two_repairs(self) -> None:
        provider = FakeProvider([{}, {}, {}, {"value": 4}])

        with self.assertRaisesRegex(ValueError, "three attempts"):
            StructuredLLMClient(provider).generate_structured("extract", {}, Answer)

        self.assertEqual(provider.calls, 3)

    def test_error_exposes_validation_field(self) -> None:
        provider = FakeProvider([{}, {}, {}])

        with self.assertRaisesRegex(ValueError, "value: Field required"):
            StructuredLLMClient(provider).generate_structured("extract", {}, Answer)


class CostControlTests(unittest.TestCase):
    def test_warns_at_eighty_percent_and_blocks_nonessential_at_budget(self) -> None:
        tracker = CostTracker(monthly_budget=100)
        tracker.record(80)
        self.assertTrue(tracker.should_warn)

        tracker.record(20)
        with self.assertRaises(BudgetExceededError):
            tracker.ensure_allowed(essential=False)
        tracker.ensure_allowed(essential=True)


class DeepWikiSafetyTests(unittest.TestCase):
    def test_only_accepts_https_public_github_repository_urls(self) -> None:
        self.assertEqual(
            validate_public_github_url("https://github.com/owner/repo"),
            "https://github.com/owner/repo",
        )
        for url in [
            "http://github.com/owner/repo",
            "https://gitlab.com/owner/repo",
            "https://github.com/owner",
            "https://github.com/owner/repo/issues",
            "https://user:token@github.com/owner/repo",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_public_github_url(url)


class FailingAdapter:
    def write_note(self, path: str, content: str) -> None:
        raise ConnectionError("offline")


class NoteFallbackTests(unittest.TestCase):
    def test_preserves_failed_note_in_export_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            writer = ResilientNoteWriter(FailingAdapter(), Path(directory))

            result = writer.write_note("Profile/Learner.md", "profile")

            self.assertFalse(result.synced)
            self.assertEqual(result.export_path.read_text(encoding="utf-8"), "profile")
            self.assertTrue(str(result.export_path).endswith("Profile\\Learner.md"))


if __name__ == "__main__":
    unittest.main()
