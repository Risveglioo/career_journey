import unittest
from io import BytesIO

from docx import Document

from career_os_bridge.services.document_text import extract_document_text


class DocumentTextTests(unittest.TestCase):
    def test_reads_utf8_text(self):
        self.assertEqual(
            extract_document_text("job.txt", "测试开发工程师".encode()),
            "测试开发工程师",
        )

    def test_reads_docx_paragraphs_and_tables(self):
        document = Document()
        document.add_paragraph("岗位职责")
        table = document.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "技能"
        table.rows[0].cells[1].text = "Python"
        output = BytesIO()
        document.save(output)

        text = extract_document_text("job.docx", output.getvalue())

        self.assertIn("岗位职责", text)
        self.assertIn("技能\tPython", text)

    def test_rejects_empty_documents(self):
        with self.assertRaisesRegex(ValueError, "没有从文件中提取到文字"):
            extract_document_text("empty.txt", b"")

    def test_rejects_unknown_extension(self):
        with self.assertRaisesRegex(ValueError, "不支持的文件格式"):
            extract_document_text("job.xlsx", b"data")

    def test_cleans_zero_width_and_nbsp_characters(self):
        dirty = (
            "岗位职责﻿\n"
            "- 负责测试﻿\n"
            "任职要求\xa0\xa0\n"
        )
        from career_os_bridge.services.document_text import _clean_invisible_chars
        clean = _clean_invisible_chars(dirty)
        self.assertNotIn("﻿", clean)
        self.assertNotIn("\xa0", clean)
        self.assertIn("岗位职责\n- 负责测试\n任职要求  ", clean)


if __name__ == "__main__":
    unittest.main()
