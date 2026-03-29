"""
Report Exporter — writes JSON and CSV processing reports.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from utils.logger import get_logger

log = get_logger(__name__)

_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "output"
_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class FileReport:
    """Per-file processing outcome."""
    file_path: str
    status: str          # "ok" | "error" | "skipped"
    replacements: int = 0
    rules_triggered: list[str] = field(default_factory=list)
    error_message: Optional[str] = None


class ReportExporter:
    """Accumulates :class:`FileReport` entries and writes them to disk."""

    def __init__(self) -> None:
        self._reports: list[FileReport] = []
        self._started_at: str = datetime.now().isoformat(timespec="seconds")

    def add(self, report: FileReport) -> None:
        self._reports.append(report)

    def export_json(self, dest: Path | None = None) -> Path:
        if dest is None:
            dest = _OUTPUT_DIR / f"report_{_timestamp()}.json"
        payload = {
            "started_at": self._started_at,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "total_files": len(self._reports),
            "total_replacements": sum(r.replacements for r in self._reports),
            "files": [self._report_dict(r) for r in self._reports],
        }
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        log.info("JSON report written → %s", dest)
        return dest

    def export_csv(self, dest: Path | None = None) -> Path:
        if dest is None:
            dest = _OUTPUT_DIR / f"report_{_timestamp()}.csv"
        with dest.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["file_path", "status", "replacements", "rules_triggered", "error_message"],
            )
            writer.writeheader()
            for r in self._reports:
                writer.writerow(self._report_dict(r))
        log.info("CSV report written → %s", dest)
        return dest

    @staticmethod
    def _report_dict(r: FileReport) -> dict:
        return {
            "file_path": r.file_path,
            "status": r.status,
            "replacements": r.replacements,
            "rules_triggered": ", ".join(r.rules_triggered),
            "error_message": r.error_message or "",
        }


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")
