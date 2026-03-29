"""
DOCX Handler — read and write Word documents while preserving formatting.

Strategy for run-splitting:
  DOCX paragraphs are composed of "runs" — consecutive spans that share
  formatting.  A single logical word can be split across several runs,
  which breaks simple per-run replacement.  We therefore:

  1. Concatenate all run texts within a paragraph into one string.
  2. Apply replacement to that string.
  3. Write the result back into the *first* run of the paragraph and
     clear all subsequent runs.

  This approach is pragmatic: it preserves paragraph-level formatting
  (bold paragraphs stay bold) but collapses intra-paragraph run splits.
  Full character-level formatting preservation would require a much more
  complex diffing algorithm and is beyond the scope of this MVP.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from utils.logger import get_logger

log = get_logger(__name__)

try:
    from docx import Document
    from docx.oxml.ns import qn
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    log.warning("python-docx not installed — DOCX support disabled.")


def _require_docx() -> None:
    if not DOCX_AVAILABLE:
        raise ImportError(
            "python-docx is required for DOCX support. "
            "Install it with: pip install python-docx"
        )


def read(path: Path) -> str:
    """Extract full text from a DOCX file (paragraphs joined by newlines)."""
    _require_docx()
    log.debug("Reading DOCX: %s", path)
    doc = Document(str(path))
    lines = []
    for para in doc.paragraphs:
        lines.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    lines.append(para.text)
    return "\n".join(lines)


def apply_replacer(path: Path, replacer: Callable[[str], str], dest: Path) -> int:
    """Apply *replacer* function to every paragraph in *path*, save to *dest*.

    Returns the total number of paragraphs modified.
    """
    _require_docx()
    log.debug("Processing DOCX: %s → %s", path, dest)
    doc = Document(str(path))
    modified_count = 0

    def _process_paragraphs(paragraphs) -> None:
        nonlocal modified_count
        for para in paragraphs:
            if not para.runs:
                continue
            original_text = "".join(run.text for run in para.runs)
            new_text = replacer(original_text)
            if new_text != original_text:
                modified_count += 1
                # Write result into first run, blank the rest
                para.runs[0].text = new_text
                for run in para.runs[1:]:
                    run.text = ""

    _process_paragraphs(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                _process_paragraphs(cell.paragraphs)

    dest.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dest))
    return modified_count


def write(path: Path, content: str) -> None:
    """Create a new DOCX at *path* from plain *content* (one paragraph per line)."""
    _require_docx()
    doc = Document()
    for line in content.splitlines():
        doc.add_paragraph(line)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
