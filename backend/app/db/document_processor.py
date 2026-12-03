"""Text extraction for uploaded PDF, Markdown and plain-text files."""

import io
import re
from pathlib import Path


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        return _extract_pdf(file_bytes)
    if extension in {".md", ".markdown"}:
        return _extract_markdown(file_bytes)
    if extension == ".txt":
        return file_bytes.decode("utf-8", errors="replace").strip()
    raise ValueError(f"Unsupported file type: {extension!r}. Supported: .pdf, .md, .markdown, .txt")


def _extract_pdf(file_bytes: bytes) -> str:
    from pypdf import PdfReader

    pages = []
    for number, page in enumerate(PdfReader(io.BytesIO(file_bytes)).pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"[Page {number}]\n{text}")
    return "\n\n".join(pages)


MARKDOWN_RULES = [
    (r"\A---\n.*?\n---\n", "", re.DOTALL),        # frontmatter
    (r"<!--.*?-->", "", re.DOTALL),
    (r"^#{1,6}\s+", "", re.MULTILINE),
    (r"`([^`]+)`", r"\1", 0),
    (r"\*{1,3}([^*\n]+)\*{1,3}", r"\1", 0),
    (r"\[([^\]]+)\]\([^)]+\)", r"\1", 0),
    (r"\n{3,}", "\n\n", 0),
]


def _extract_markdown(file_bytes: bytes) -> str:
    text = file_bytes.decode("utf-8", errors="replace")
    for pattern, replacement, flags in MARKDOWN_RULES:
        text = re.sub(pattern, replacement, text, flags=flags)
    return text.strip()


def source_slug_from_filename(filename: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", Path(filename).stem.lower())
    return slug.strip("_")[:80]
