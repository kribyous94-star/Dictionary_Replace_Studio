"""
Preview Dialog — side-by-side diff view before applying changes.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QWidget,
)

from core.preview_engine import PreviewResult


class PreviewDialog(QDialog):
    """Shows original vs. modified text and per-rule statistics."""

    def __init__(self, file_path: Path, preview: PreviewResult, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Preview — {file_path.name}")
        self.resize(900, 600)
        self._preview = preview
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Summary label
        summary = QLabel(
            f"Total replacements: <b>{self._preview.total_replacements}</b>"
        )
        summary.setTextFormat(Qt.TextFormat.RichText)
        root.addWidget(summary)

        tabs = QTabWidget()
        root.addWidget(tabs)

        # --- Side-by-side tab ---
        split_widget = QWidget()
        split_layout = QHBoxLayout(split_widget)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        orig_box = QVBoxLayout()
        orig_box.addWidget(QLabel("Original"))
        self.orig_view = QTextEdit()
        self.orig_view.setReadOnly(True)
        self.orig_view.setPlainText(self._preview.original)
        orig_box.addWidget(self.orig_view)

        mod_box = QVBoxLayout()
        mod_box.addWidget(QLabel("Modified"))
        self.mod_view = QTextEdit()
        self.mod_view.setReadOnly(True)
        self.mod_view.setPlainText(self._preview.modified)
        mod_box.addWidget(self.mod_view)

        orig_w = QWidget()
        orig_w.setLayout(orig_box)
        mod_w = QWidget()
        mod_w.setLayout(mod_box)

        splitter.addWidget(orig_w)
        splitter.addWidget(mod_w)
        split_layout.addWidget(splitter)
        tabs.addTab(split_widget, "Side by Side")

        # --- Diff tab ---
        self.diff_view = QTextEdit()
        self.diff_view.setReadOnly(True)
        self.diff_view.setFontFamily("Monospace")
        if self._preview.original != self._preview.modified:
            import difflib
            diff = difflib.unified_diff(
                self._preview.original.splitlines(keepends=True),
                self._preview.modified.splitlines(keepends=True),
                fromfile="original",
                tofile="modified",
            )
            self.diff_view.setPlainText("".join(diff))
        else:
            self.diff_view.setPlainText("(no changes)")
        tabs.addTab(self.diff_view, "Unified Diff")

        # --- Stats tab ---
        stats_table = QTableWidget(0, 3)
        stats_table.setHorizontalHeaderLabels(["Pattern", "Replacements", "Error"])
        stats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        stats_table.verticalHeader().setVisible(False)
        stats_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        for stat in self._preview.rule_stats:
            row = stats_table.rowCount()
            stats_table.insertRow(row)
            stats_table.setItem(row, 0, QTableWidgetItem(stat["pattern"]))
            stats_table.setItem(row, 1, QTableWidgetItem(str(stat["count"])))
            stats_table.setItem(row, 2, QTableWidgetItem(stat.get("error") or ""))

        tabs.addTab(stats_table, "Rule Statistics")

        # Close button
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
        root.addLayout(btn_row)
