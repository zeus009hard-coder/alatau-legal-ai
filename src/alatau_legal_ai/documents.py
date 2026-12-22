"""Read explicitly selected files within a configured document root."""
from __future__ import annotations

import os
import zipfile
from pathlib import Path
from typing import Any

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TEXT_CHARS = 200_000
MAX_DOCX_EXPANDED = 40 * 1024 * 1024
MAX_PDF_PAGES = 100
SUPPORTED = {".txt", ".md", ".docx", ".pdf"}


class DocumentError(ValueError):
    """Expected input or extraction failure."""


def configured_root() -> Path:
    return Path(os.environ.get("ALATAU_DOCUMENT_ROOT", ".")).expanduser().resolve()


def resolve_document(root: Path, relative_path: str) -> Path:
    root = root.resolve()
    path = Path(relative_path)
    if path.is_absolute() or path.drive or ".." in path.parts:
        raise DocumentError("Provide a relative path within the document root.")
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise DocumentError("Path escapes the document root.")
    if not target.is_file():
        raise DocumentError("Document not found or not a regular file.")
    if target.suffix.lower() not in SUPPORTED:
        raise DocumentError("Supported formats: TXT, MD, DOCX, PDF.")
    if target.stat().st_size > MAX_FILE_BYTES:
        raise DocumentError("Document exceeds the 10 MiB input limit.")
    return target


def validate_text(text: str) -> str:
    if len(text) > MAX_TEXT_CHARS:
        raise DocumentError("Text exceeds the 200,000-character limit; split it locally.")
    return text


def _read_docx(path: Path) -> str:
    from docx import Document

    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > 2000 or sum(e.file_size for e in entries) > MAX_DOCX_EXPANDED:
            raise DocumentError("DOCX exceeds the expanded archive limit.")
    doc = Document(path)
    lines = []
    # Preserve body paragraph/table order (python-docx 1.2).
    for block in doc.iter_inner_content():
        if hasattr(block, "text"):
            lines.append(block.text)
        else:
            for row in block.rows:
                lines.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(lines)


def _read_pdf(path: Path) -> tuple[str, list[str]]:
    from pypdf import PdfReader

    reader = PdfReader(path)
    if reader.is_encrypted:
        raise DocumentError("Encrypted PDFs are not supported.")
    if len(reader.pages) > MAX_PDF_PAGES:
        raise DocumentError("PDF exceeds the 100-page limit.")
    parts, warnings = [], []
    total = 0
    for index, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        if not text.strip():
            warnings.append(f"Page {index} yielded no text; OCR may be needed.")
        total += len(text)
        if total > MAX_TEXT_CHARS:
            raise DocumentError("Extracted PDF exceeds the text limit.")
        parts.append(text)
    return "\n".join(parts), warnings


def read_document(relative_path: str, root: Path | None = None) -> dict[str, Any]:
    """Return extracted body text and extraction limitations, never write files."""
    target = resolve_document(root if root is not None else configured_root(), relative_path)
    suffix = target.suffix.lower()
    warnings = []
    try:
        if suffix in {".txt", ".md"}:
            text = target.read_text(encoding="utf-8-sig")
        elif suffix == ".docx":
            text = _read_docx(target)
            warnings.append("Body paragraphs and tables only; headers, footnotes and tracked revisions may be omitted.")
        else:
            text, warnings = _read_pdf(target)
            warnings.append("PDF extraction may alter reading order; OCR is not included.")
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"Unable to extract {suffix} document ({type(exc).__name__}).") from exc
    validate_text(text)
    if not text.strip():
        warnings.append("No readable body text was extracted.")
    return {"path": relative_path, "format": suffix[1:], "characters": len(text),
            "text": text, "warnings": warnings}
