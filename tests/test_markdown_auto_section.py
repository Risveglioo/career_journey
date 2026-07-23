import unittest

from career_os_bridge.services.markdown_sections import patch_auto_section


class PatchAutoSectionTests(unittest.TestCase):
    def test_appends_marked_section_when_note_has_none(self) -> None:
        original = "# Profile\n\nUser notes.\n"

        result = patch_auto_section(original, "Generated profile")

        self.assertEqual(
            result,
            "# Profile\n\nUser notes.\n\n"
            "<!-- career-os:auto:start -->\n"
            "Generated profile\n"
            "<!-- career-os:auto:end -->\n",
        )

    def test_replaces_only_existing_auto_section(self) -> None:
        original = (
            "# Profile\n\n"
            "Manual introduction.\n\n"
            "<!-- career-os:auto:start -->\n"
            "Old generated content\n"
            "<!-- career-os:auto:end -->\n\n"
            "Manual footer.\n"
        )

        result = patch_auto_section(original, "New generated content")

        self.assertIn("Manual introduction.", result)
        self.assertIn("Manual footer.", result)
        self.assertIn("New generated content", result)
        self.assertNotIn("Old generated content", result)

    def test_rejects_unbalanced_markers(self) -> None:
        original = "# Profile\n\n<!-- career-os:auto:start -->\nBroken"

        with self.assertRaisesRegex(ValueError, "unbalanced"):
            patch_auto_section(original, "Generated profile")

    def test_rejects_multiple_auto_sections(self) -> None:
        block = (
            "<!-- career-os:auto:start -->\n"
            "Generated\n"
            "<!-- career-os:auto:end -->"
        )

        with self.assertRaisesRegex(ValueError, "multiple"):
            patch_auto_section(f"{block}\n{block}", "Replacement")


if __name__ == "__main__":
    unittest.main()

