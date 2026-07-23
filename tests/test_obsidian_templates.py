import unittest

from career_os_bridge.services.obsidian_templates import sync_core_templates


class Adapter:
    def __init__(self):
        self.notes = {}

    def patch_auto_section(self, path, content):
        self.notes[path] = content


class ObsidianTemplateTests(unittest.TestCase):
    def test_syncs_all_core_templates_to_expected_paths(self) -> None:
        adapter = Adapter()
        paths = sync_core_templates(adapter)
        self.assertEqual(len(paths), 6)
        self.assertIn("Dashboard.md", paths)
        self.assertIn("Profile/Learner-Profile.md", paths)
        self.assertIn("Projects/Repo-Learning-Index.md", paths)
        self.assertIn("## Current Focus", adapter.notes["Dashboard.md"])


if __name__ == "__main__":
    unittest.main()
