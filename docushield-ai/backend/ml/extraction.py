"""Text extraction for PDF, DOCX and TXT documents."""
import re

from docx import Document as DocxDocument
from pypdf import PdfReader


def extract_pdf(path):
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:  # a single bad page should not abort extraction
            pages.append("")
    return "\n".join(pages), len(reader.pages)


def extract_docx(path):
    doc = DocxDocument(path)
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts), None


def extract_txt(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            return raw.decode(enc), None
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), None


EXTRACTORS = {"pdf": extract_pdf, "docx": extract_docx, "txt": extract_txt}


def clean_text(text):
    """Normalise whitespace and repair common extraction artefacts."""
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)          # broken hyphenation
    text = re.sub(r"[­​﻿]", "", text)       # soft hyphen / zero-width
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(path, file_type):
    raw, pages = EXTRACTORS[file_type](path)
    return clean_text(raw), pages
