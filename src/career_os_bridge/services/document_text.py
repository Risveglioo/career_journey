import re
from io import BytesIO
from pathlib import Path


SUPPORTED_DOCUMENT_TYPES = ["pdf", "docx", "txt", "md", "rtf"]

# WPS Office 等工具会在 DOCX 中嵌入零宽字符（如 U+FEFF BOM）和
# 不换行空格（\\xa0），这些字符会导致后续 DeepSeek 锚点匹配失败。
_INVISIBLE_RE = re.compile(
    "[﻿​‌‍]"
)


def _clean_invisible_chars(text: str) -> str:
    """Remove zero-width / invisible characters that break AI quote matching."""
    text = _INVISIBLE_RE.sub("", text)
    text = text.replace("\xa0", " ")
    return text


def extract_document_text(filename: str, content: bytes) -> str:
    """Extract readable text from a common JD or resume document."""
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        text = _decode_text(content)
    elif suffix == ".pdf":
        text = _extract_pdf(content)
    elif suffix == ".docx":
        text = _extract_docx(content)
    elif suffix == ".rtf":
        text = _extract_rtf(content)
    else:
        raise ValueError(f"不支持的文件格式：{suffix or '无扩展名'}")

    text = _clean_invisible_chars(text)
    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if not cleaned:
        raise ValueError("没有从文件中提取到文字；扫描版 PDF 请先进行 OCR。")
    return cleaned


def _decode_text(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("文本文件编码无法识别，请转换为 UTF-8 后重试。")


def _extract_pdf(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(content))
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx(content: bytes) -> str:
    from docx import Document

    document = Document(BytesIO(content))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        paragraphs.extend(
            "\t".join(cell.text for cell in row.cells) for row in table.rows
        )
    return "\n".join(paragraphs)


def _extract_rtf(content: bytes) -> str:
    text = _decode_text(content)
    text = re.sub(r"\\par[d]?\b", "\n", text)
    text = re.sub(r"\\'[0-9a-fA-F]{2}", "", text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
    return re.sub(r"[{}]", "", text)
