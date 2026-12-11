"""PDF text extraction and text chunking utilities for MEMORA AI."""

from __future__ import annotations

import re
from typing import BinaryIO

from PyPDF2 import PdfReader


def extract_text_from_pdf(file_obj: BinaryIO) -> tuple[str, int]:
    """Extract text and page count from a PDF file-like object using PyPDF2."""
    reader = PdfReader(file_obj)
    page_count = len(reader.pages)
    pages_text: list[str] = []

    for idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        cleaned = re.sub(r"[ \t]+", " ", raw).strip()
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        if cleaned:
            pages_text.append(f"[Page {idx}]\n{cleaned}")

    return "\n\n".join(pages_text), page_count


def chunk_text(text: str, max_words: int = 120, overlap_words: int = 25) -> list[str]:
    """Split text into overlapping word chunks for granular TF-IDF retrieval."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []

    words = cleaned.split(" ")
    if len(words) <= max_words:
        return [cleaned]

    chunks: list[str] = []
    step = max(1, max_words - overlap_words)
    for start in range(0, len(words), step):
        end = start + max_words
        chunk = " ".join(words[start:end]).strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break
    return chunks
