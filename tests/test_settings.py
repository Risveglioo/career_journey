import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from career_os_bridge.config import Settings, load_dotenv


class SettingsTests(unittest.TestCase):
    def test_reads_deepseek_configuration_from_environment(self) -> None:
        environment = {
            "DEEPSEEK_API_KEY": "secret",
            "DEEPSEEK_BASE_URL": "https://api.deepseek.com",
            "DEEPSEEK_MODEL": "deepseek-chat",
            "CAREER_OS_MONTHLY_BUDGET_CNY": "80",
        }

        with patch.dict(os.environ, environment, clear=True):
            settings = Settings.from_environment()

        self.assertEqual(settings.deepseek_api_key, "secret")
        self.assertEqual(settings.deepseek_model, "deepseek-chat")
        self.assertEqual(settings.monthly_budget_cny, 80)

    def test_requires_api_key_only_when_ai_is_used(self) -> None:
        settings = Settings(deepseek_api_key=None)

        with self.assertRaisesRegex(ValueError, "DEEPSEEK_API_KEY"):
            settings.require_deepseek()

    def test_dotenv_does_not_override_existing_environment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(
                "DEEPSEEK_API_KEY=from-file\nDEEPSEEK_MODEL=deepseek-reasoner\n",
                encoding="utf-8",
            )
            with patch.dict(
                os.environ, {"DEEPSEEK_API_KEY": "existing"}, clear=True
            ):
                load_dotenv(path)
                self.assertEqual(os.environ["DEEPSEEK_API_KEY"], "existing")
                self.assertEqual(os.environ["DEEPSEEK_MODEL"], "deepseek-reasoner")

    def test_dotenv_rejects_malformed_lines(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("NOT-VALID\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "line 1"):
                load_dotenv(path)


if __name__ == "__main__":
    unittest.main()
