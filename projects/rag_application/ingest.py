"""Document ingestion and heading-aware chunking."""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)
SUPPORTED = {".md", ".txt", ".pdf"}


@dataclass(frozen=True)
class Document:
    doc_id: str
    source: str
    title: str
    text: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    title: str
    section: str
    text: str
    metadata: dict[str, str] = field(default_factory=dict, hash=False, compare=False)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Install pypdf to ingest PDF files: pip install pypdf") from exc
    return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)


def load_documents(directory: str | Path) -> list[Document]:
    """Load every supported file under `directory` (sorted for reproducibility)."""
    root = Path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"Corpus directory not found: {root}")
    docs = []
    for path in sorted(p for p in root.rglob("*") if p.suffix.lower() in SUPPORTED):
        text = (
            _read_pdf(path) if path.suffix.lower() == ".pdf" else path.read_text(encoding="utf-8")
        )
        if not text.strip():
            logger.warning("Skipping empty document %s", path)
            continue
        heading = re.search(r"^#\s+(.+)$", text, flags=re.MULTILINE)
        title = heading.group(1).strip() if heading else path.stem.replace("_", " ").title()
        doc_id = hashlib.sha1(path.relative_to(root).as_posix().encode()).hexdigest()[:10]
        docs.append(Document(doc_id, path.relative_to(root).as_posix(), title, text))
    logger.info("Loaded %d documents from %s", len(docs), root)
    return docs


def _sections(text: str) -> list[tuple[str, str]]:
    """Split Markdown into (section heading, body) pairs on '#'/'##' headings."""
    parts: list[tuple[str, str]] = []
    current, buf = "Introduction", []
    for line in text.splitlines():
        match = re.match(r"^#{1,3}\s+(.+)$", line)
        if match:
            if "".join(buf).strip():
                parts.append((current, "\n".join(buf).strip()))
            current, buf = match.group(1).strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        parts.append((current, "\n".join(buf).strip()))
    return parts


def chunk_documents(docs: list[Document], max_words: int = 160, overlap: int = 30) -> list[Chunk]:
    """Heading-aware chunks; long sections are windowed with `overlap` words of context."""
    if not 0 <= overlap < max_words:
        raise ValueError("overlap must be >= 0 and smaller than max_words")
    chunks = []
    for doc in docs:
        for section, body in _sections(doc.text):
            words = body.split()
            step = max_words - overlap
            for i, start in enumerate(range(0, max(len(words) - overlap, 1), step)):
                piece = " ".join(words[start : start + max_words])
                chunks.append(
                    Chunk(
                        f"{doc.doc_id}-{len(chunks)}-{i}",
                        doc.doc_id,
                        doc.source,
                        doc.title,
                        section,
                        piece,
                    )
                )
    return chunks
