"""
File-system helpers used throughout the application.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterator

SUPPORTED_EXTENSIONS = {".txt", ".docx", ".pdf"}


def iter_files(
    root: Path,
    recursive: bool = False,
    extensions: set[str] | None = None,
) -> Iterator[Path]:
    """Yield files under *root* whose suffix is in *extensions*.

    Args:
        root: Directory to scan (or a single file path).
        recursive: If True, descend into sub-directories.
        extensions: Set of lowercase suffixes (e.g. ``{".txt", ".docx"}``).
                    Defaults to :data:`SUPPORTED_EXTENSIONS`.
    """
    if extensions is None:
        extensions = SUPPORTED_EXTENSIONS

    if root.is_file():
        if root.suffix.lower() in extensions:
            yield root
        return

    glob_pattern = "**/*" if recursive else "*"
    for path in root.glob(glob_pattern):
        if path.is_file() and path.suffix.lower() in extensions:
            yield path


def safe_read_text(path: Path, encoding: str = "utf-8") -> str:
    """Read *path* as text, falling back to latin-1 if UTF-8 fails."""
    try:
        return path.read_text(encoding=encoding)
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")


def safe_write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Write *content* to *path*, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)


def resolve_output_path(
    source: Path,
    output_dir: Path | None,
    overwrite: bool,
) -> Path:
    """Determine where to write the processed file.

    Args:
        source: Original file path.
        output_dir: If provided, write output here (mirroring sub-structure).
        overwrite: If True and no *output_dir*, return *source* itself.
    """
    if output_dir is not None:
        return output_dir / source.name
    if overwrite:
        return source
    # Default: write next to the original with a suffix
    return source.with_stem(source.stem + "_replaced")
