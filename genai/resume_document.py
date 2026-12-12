"""Resume text extraction and source-aware chunking."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader


@dataclass(frozen=True)
class ResumeChunk:
    text: str
    source: str
    page: int | None = None


def extract_resume(filename: str, content: bytes) -> list[tuple[int | None, str]]:
    """Extract text from a PDF or plain-text resume without writing it to disk."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            pages = PdfReader(BytesIO(content)).pages
            extracted = [(index + 1, page.extract_text() or "") for index, page in enumerate(pages)]
        except Exception as exc:
            raise ValueError(
                "Could not read this PDF. Try exporting it again, or upload a text file."
            ) from exc
    elif suffix == ".docx":
        try:
            with ZipFile(BytesIO(content)) as archive:
                document = ElementTree.fromstring(archive.read("word/document.xml"))
            namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            extracted = [
                (None, "\n".join(
                    "".join(node.text or "" for node in paragraph.iter(f"{namespace}t"))
                    for paragraph in document.iter(f"{namespace}p")
                ))
            ]
        except (BadZipFile, KeyError, ElementTree.ParseError) as exc:
            raise ValueError(
                "Could not read this DOCX file. Try exporting it again, or upload a PDF."
            ) from exc
    elif suffix in {".txt", ".md"}:
        try:
            extracted = [(None, content.decode("utf-8-sig"))]
        except UnicodeDecodeError as exc:
            raise ValueError("Text resumes must be encoded as UTF-8.") from exc
    else:
        raise ValueError("Upload a PDF, DOCX, TXT, or Markdown (.md) resume.")

    if not any(text.strip() for _, text in extracted):
        raise ValueError(
            "No selectable text was found. This may be a scanned PDF; run OCR or upload a text-based PDF."
        )
    return extracted


def chunk_resume(
    pages: list[tuple[int | None, str]],
    source: str,
    chunk_words: int = 220,
    overlap_words: int = 40,
) -> list[ResumeChunk]:
    """Split extracted pages into overlapping chunks while retaining page citations."""
    if chunk_words < 1:
        raise ValueError("chunk_words must be positive.")
    if overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("overlap_words must be non-negative and smaller than chunk_words.")

    chunks: list[ResumeChunk] = []
    step = chunk_words - overlap_words
    for page_number, text in pages:
        words = re.findall(r"\S+", text)
        for start in range(0, len(words), step):
            part = words[start : start + chunk_words]
            if not part:
                continue
            chunks.append(ResumeChunk(text=" ".join(part), source=source, page=page_number))
            if start + chunk_words >= len(words):
                break
    return chunks
