import json
import tempfile
import unittest
from pathlib import Path

from career_os_bridge.adapters.obsidian import FileSystemObsidianAdapter
from career_os_bridge.workflows.career import run_career_workflow


class CareerWorkflowTests(unittest.TestCase):
    def test_imports_deduplicates_and_exports_traceable_skill_map(self) -> None:
        jobs = [
            {
                "id": "jd-1",
                "title": "AI测试工程师",
                "source": "manual",
                "collected_at": "2026-07-16",
                "raw_text": "Python 接口测试",
                "skills": [
                    {"name": "Python", "category": "programming"},
                    {"name": "接口测试", "category": "testing"},
                ],
            },
            {
                "id": "jd-duplicate",
                "title": "AI测试工程师",
                "source": "manual",
                "collected_at": "2026-07-16",
                "raw_text": " Python  接口测试 ",
                "skills": [{"name": "Python", "category": "programming"}],
            },
            {
                "id": "jd-2",
                "title": "测试开发工程师",
                "source": "manual",
                "collected_at": "2026-07-16",
                "raw_text": "Python Playwright",
                "skills": [
                    {"name": "Python", "category": "programming"},
                    {"name": "Playwright", "category": "testing"},
                ],
            },
        ]
        aliases = {"Python": [], "API Testing": ["接口测试"]}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            jobs_path = root / "jobs.json"
            aliases_path = root / "aliases.json"
            jobs_path.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
            aliases_path.write_text(
                json.dumps(aliases, ensure_ascii=False), encoding="utf-8"
            )

            result = run_career_workflow(jobs_path, aliases_path, root / "exports")

            self.assertEqual(result.sample_count, 2)
            exported = json.loads(result.json_path.read_text(encoding="utf-8"))
            self.assertEqual(exported[0]["name"], "Python")
            self.assertEqual(exported[0]["evidence_sources"], ["jd-1", "jd-2"])
            markdown = result.markdown_path.read_text(encoding="utf-8")
            self.assertIn("样本数量：2", markdown)
            self.assertIn("| Python | programming | 100% | high |", markdown)

    def test_file_adapter_patches_generated_section_and_preserves_manual_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            adapter = FileSystemObsidianAdapter(Path(directory))
            adapter.write_note("Profile/Learner.md", "# Profile\n\nManual note.\n")

            adapter.patch_auto_section("Profile/Learner.md", "Generated v1")
            adapter.patch_auto_section("Profile/Learner.md", "Generated v2")

            content = adapter.read_note("Profile/Learner.md")
            self.assertIn("Manual note.", content)
            self.assertIn("Generated v2", content)
            self.assertNotIn("Generated v1", content)
            self.assertEqual(content.count("career-os:auto:start"), 1)

    def test_file_adapter_rejects_path_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            adapter = FileSystemObsidianAdapter(Path(directory))

            with self.assertRaises(ValueError):
                adapter.write_note("../outside.md", "unsafe")


if __name__ == "__main__":
    unittest.main()

