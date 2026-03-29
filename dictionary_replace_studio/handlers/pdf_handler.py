"""
PDF Handler — text extraction and replacement via PyMuPDF.

Limitations:
  * Image-based PDFs cannot be processed — a warning is raised.
  * PDF replacement reconstructs a text-only output (TXT or DOCX),
    because reliably editing PDF text while preserving layout requires
    commercial-grade tooling.
  * The handler offers a ``rebuild_pdf`` option (experimental) that
    uses PyMuPDF's redaction API to overwrite text spans in-place.
    This works best for simple, single-font documents.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Literal

from utils.logger import get_logger

log = get_logger(__name__)

PDFOutputMode = Literal["txt", "docx", "pdf"]

try:
    import fitz  # PyMuPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    log.warning("PyMuPDF not installed — PDF support disabled.")


def _require_fitz() -> None:
    if not PDF_AVAILABLE:
        raise ImportError(
            "PyMuPDF is required for PDF support. "
            "Install it with: pip install pymupdf"
        )


# --------------------------------------------------------------------------- #
# Read                                                                         #
# --------------------------------------------------------------------------- #

def read(path: Path) -> str:
    """Extract text from a PDF. Raises RuntimeError for image-based PDFs."""
    _require_fitz()
    log.debug("Reading PDF: %s", path)
    doc = fitz.open(str(path))
    pages_text: list[str] = []
    image_only_pages = 0

    for page in doc:
        text = page.get_text("text")
        if not text.strip():
            image_only_pages += 1
        pages_text.append(text)

    doc.close()

    if image_only_pages == len(pages_text):
        raise RuntimeError(
            f"'{path.name}' appears to be image-based (no extractable text). "
            "OCR is required to process this file."
        )
    if image_only_pages:
        log.warning(
            "'%s' has %d image-only page(s) — those pages will be skipped.",
            path.name,
            image_only_pages,
        )

    return "\n".join(pages_text)


# --------------------------------------------------------------------------- #
# Write                                                                        #
# --------------------------------------------------------------------------- #

def apply_replacer(
    path: Path,
    replacer: Callable[[str], str],
    dest: Path,
    output_mode: PDFOutputMode = "txt",
) -> None:
    """Apply *replacer* to *path* and write the result to *dest*.

    Args:
        path: Source PDF.
        replacer: Function that takes a text string and returns the modified version.
        dest: Destination file path.
        output_mode: ``"txt"`` (default) or ``"docx"`` (plain export) or
                     ``"pdf"`` (experimental in-place redaction).
    """
    _require_fitz()

    if output_mode == "pdf":
        _rebuild_pdf(path, replacer, dest)
    elif output_mode == "docx":
        text = read(path)
        new_text = replacer(text)
        from handlers import docx_handler
        docx_handler.write(dest, new_text)
    else:
        text = read(path)
        new_text = replacer(text)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(new_text, encoding="utf-8")


def _rebuild_pdf(path: Path, replacer: Callable[[str], str], dest: Path) -> None:
    """Experimental: redact and rewrite text within the PDF itself.

    Uses PyMuPDF's redaction annotation API to blank matched text and
    insert replacement text at the same position.  Results vary by font
    and layout complexity.
    """
    doc = fitz.open(str(path))
    for page in doc:
        blocks = page.get_text("blocks")
        for block in blocks:
            # block = (x0, y0, x1, y1, "text", block_no, block_type)
            if block[6] != 0:   # 0 = text block
                continue
            original_span = block[4]
            new_span = replacer(original_span)
            if new_span == original_span:
                continue
            rect = fitz.Rect(block[:4])
            page.add_redact_annot(rect)
            page.apply_redactions()
            # Reinsert modified text at original position
            page.insert_text(
                rect.tl,
                new_span,
                fontsize=11,
                color=(0, 0, 0),
            )

    dest.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dest))
    doc.close()
