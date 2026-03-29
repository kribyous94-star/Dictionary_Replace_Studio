"""
File Scanner — discovers processable files based on user selections.
"""
from __future__ import annotations

from pathlib import Path

from utils.file_utils import iter_files, SUPPORTED_EXTENSIONS
from utils.logger import get_logger

log = get_logger(__name__)


class FileScanner:
    """Discovers files given a root path and options."""

    def __init__(
        self,
        root: Path,
        recursive: bool = False,
        extensions: set[str] | None = None,
    ) -> None:
        self.root = root
        self.recursive = recursive
        self.extensions = extensions or SUPPORTED_EXTENSIONS

    def scan(self) -> list[Path]:
        """Return a sorted list of matching file paths."""
        files = sorted(iter_files(self.root, self.recursive, self.extensions))
        log.info(
            "Scanned '%s' (recursive=%s) → %d file(s) found.",
            self.root,
            self.recursive,
            len(files),
        )
        return files
