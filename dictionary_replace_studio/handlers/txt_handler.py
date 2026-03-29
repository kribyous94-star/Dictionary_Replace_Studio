"""
TXT Handler — plain-text file read/write.
"""
from __future__ import annotations

from pathlib import Path

from utils.file_utils import safe_read_text, safe_write_text
from utils.logger import get_logger

log = get_logger(__name__)


def read(path: Path) -> str:
    """Read a plain-text file and return its content as a string."""
    log.debug("Reading TXT: %s", path)
    return safe_read_text(path)


def write(path: Path, content: str) -> None:
    """Write *content* to *path* (creates parent dirs if needed)."""
    log.debug("Writing TXT: %s", path)
    safe_write_text(path, content)
