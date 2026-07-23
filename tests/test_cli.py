import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

from career_os_bridge.cli import main


class CliTests(unittest.TestCase):
    def test_build_skill_map_command_writes_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            jobs = root / "jobs.json"
            aliases = root / "aliases.json"
            output = root / "output"
            jobs.write_text(
                json.dumps(
                    [
                        {
                            "id": "jd-1",
                            "title": "测试开发工程师",
                            "source": "manual",
                            "collected_at": "2026-07-16",
                            "raw_text": "Python",
                            "skills": [
                                {"name": "Python", "category": "programming"}
                            ],
                        }
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            aliases.write_text('{"Python": []}', encoding="utf-8")
            stdout = StringIO()

            with redirect_stdout(stdout):
                exit_code = main(
                    [
                        "build-skill-map",
                        "--jobs",
                        str(jobs),
                        "--aliases",
                        str(aliases),
                        "--output",
                        str(output),
                    ]
                )

            self.assertEqual(exit_code, 0)
            self.assertTrue((output / "target-skill-map.json").exists())
            self.assertIn("1 unique JD samples", stdout.getvalue())

    @patch("career_os_bridge.cli.DeepWikiHTTPAdapter")
    def test_analyze_repo_command_writes_json(self, adapter_type: Mock) -> None:
        adapter_type.return_value.analyze_repository.return_value.model_dump.return_value = {
            "repository": "https://github.com/owner/repo",
            "summary": "A repo",
            "modules": [],
            "architecture_mermaid": "",
            "reading_order": [],
            "uncertainties": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "repo.json"
            exit_code = main([
                "analyze-repo", "--repository", "https://github.com/owner/repo",
                "--goal", "learn testing", "--output", str(output),
            ])
            self.assertEqual(exit_code, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["summary"], "A repo")

    @patch("career_os_bridge.cli.ResumeMatcherAdapter")
    def test_match_resume_command_writes_json(self, adapter_type: Mock) -> None:
        adapter_type.return_value.match.return_value.model_dump.return_value = {
            "skills": ["Python"], "missing_skills": ["Docker"],
            "match_score": 75, "suggestions": ["Add evidence"],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            resume, jd, output = root / "resume.txt", root / "jd.txt", root / "match.json"
            resume.write_text("Python tester", encoding="utf-8")
            jd.write_text("Python and Docker", encoding="utf-8")
            exit_code = main([
                "match-resume", "--resume", str(resume), "--jd", str(jd),
                "--output", str(output),
            ])
            self.assertEqual(exit_code, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["match_score"], 75)

    @patch("career_os_bridge.cli.ObsidianRestAdapter")
    def test_sync_obsidian_command_patches_note(self, adapter_type: Mock) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "note.md"
            source.write_text("## Generated\n\nContent", encoding="utf-8")
            with patch.dict("os.environ", {"OBSIDIAN_API_KEY": "key"}, clear=False):
                exit_code = main([
                    "sync-obsidian", "--source", str(source),
                    "--note", "Integration/smoke.md",
                ])
            self.assertEqual(exit_code, 0)
            adapter_type.return_value.patch_auto_section.assert_called_once_with(
                "Integration/smoke.md", "## Generated\n\nContent"
            )

    @patch("career_os_bridge.cli.check_service_health")
    def test_doctor_reports_all_services(self, check: Mock) -> None:
        check.side_effect = [True, True, True]
        stdout = StringIO()
        with patch.dict("os.environ", {"OBSIDIAN_API_KEY": "key"}, clear=False):
            with redirect_stdout(stdout):
                exit_code = main(["doctor"])
        self.assertEqual(exit_code, 0)
        self.assertIn("deepwiki: ok", stdout.getvalue())
        self.assertIn("resume-matcher: ok", stdout.getvalue())
        self.assertIn("obsidian: ok", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
