"""
Logs Tab — display application log messages and allow export.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QPushButton, QFileDialog, QLabel,
)

from utils.logger import get_log_path
from utils.logger import get_logger

log = get_logger(__name__)


class LogsTab(QWidget):
    """Displays log entries and provides export functionality."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()
        self._install_log_handler()

    # ------------------------------------------------------------------ #
    # UI                                                                   #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        header = QHBoxLayout()
        header.addWidget(QLabel("Application Log"))
        header.addStretch()
        self.btn_clear = QPushButton("Clear")
        self.btn_export = QPushButton("Export Log…")
        header.addWidget(self.btn_clear)
        header.addWidget(self.btn_export)
        root.addLayout(header)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.log_view.setFontFamily("Monospace")
        root.addWidget(self.log_view)

        self.btn_clear.clicked.connect(self.log_view.clear)
        self.btn_export.clicked.connect(self._on_export)

    # ------------------------------------------------------------------ #
    # Public                                                               #
    # ------------------------------------------------------------------ #

    def append_message(self, message: str) -> None:
        """Append a plain message line (called from other tabs via signal)."""
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_view.append(f"[{ts}]  {message}")

    # ------------------------------------------------------------------ #
    # Private                                                              #
    # ------------------------------------------------------------------ #

    def _install_log_handler(self) -> None:
        """Attach a logging handler that mirrors records to this widget."""
        import logging

        tab = self  # closure reference

        class _QtLogHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                try:
                    msg = self.format(record)
                    tab.log_view.append(msg)
                except Exception:
                    pass

        handler = _QtLogHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
                               datefmt="%H:%M:%S")
        )
        handler.setLevel(logging.INFO)
        logging.getLogger().addHandler(handler)

    def _on_export(self) -> None:
        dest, _ = QFileDialog.getSaveFileName(
            self, "Export Log", f"log_{datetime.now():%Y%m%d_%H%M%S}.txt",
            "Text Files (*.txt)"
        )
        if not dest:
            return
        try:
            Path(dest).write_text(self.log_view.toPlainText(), encoding="utf-8")
            self.append_message(f"Log exported → {dest}")
        except Exception as exc:
            self.append_message(f"Export failed: {exc}")
