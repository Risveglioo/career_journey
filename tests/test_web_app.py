import unittest

from streamlit.testing.v1 import AppTest


class WebAppTests(unittest.TestCase):
    def test_default_page_exposes_jd_upload_flow(self):
        app = AppTest.from_file("app.py").run(timeout=10)

        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("file_uploader")), 1)
        self.assertEqual(len(app.text_area), 1)
        self.assertIn("JD", app.text_area[0].label)
        self.assertTrue(any("JD" in title.value for title in app.title))


if __name__ == "__main__":
    unittest.main()
