"""
Dictionary Tab — view and edit the rules of the selected profile.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QComboBox, QHeaderView, QMessageBox,
)

from core.profile_manager import ProfileManager
from models.profile import Profile
from models.rule import Rule
from ui.rule_dialog import RuleDialog
from utils.logger import get_logger

log = get_logger(__name__)

_COLUMNS = ["Priority", "Pattern", "Replacement", "Mode", "Case", "Whole Word", "Enabled"]


class DictionaryTab(QWidget):
    """Displays and edits rules for the currently selected profile."""

    def __init__(self, profile_manager: ProfileManager, parent=None) -> None:
        super().__init__(parent)
        self.pm = profile_manager
        self._profile: Profile | None = None
        self._build_ui()

    # ------------------------------------------------------------------ #
    # UI                                                                   #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Header row
        header_row = QHBoxLayout()
        header_row.addWidget(QLabel("Editing profile:"))
        self.profile_label = QLabel("(none selected)")
        self.profile_label.setStyleSheet("font-weight: bold;")
        header_row.addWidget(self.profile_label)
        header_row.addStretch()
        root.addLayout(header_row)

        # Table
        self.table = QTableWidget(0, len(_COLUMNS))
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        root.addWidget(self.table)

        # Buttons
        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("Add Rule")
        self.btn_edit = QPushButton("Edit Rule")
        self.btn_delete = QPushButton("Delete Rule")
        self.btn_toggle = QPushButton("Toggle Enable")
        self.btn_up = QPushButton("▲ Up")
        self.btn_down = QPushButton("▼ Down")

        for btn in (self.btn_add, self.btn_edit, self.btn_delete,
                    self.btn_toggle, self.btn_up, self.btn_down):
            btn_row.addWidget(btn)
        btn_row.addStretch()
        root.addLayout(btn_row)

        self.btn_add.clicked.connect(self._on_add)
        self.btn_edit.clicked.connect(self._on_edit)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_toggle.clicked.connect(self._on_toggle)
        self.btn_up.clicked.connect(self._on_move_up)
        self.btn_down.clicked.connect(self._on_move_down)
        self.table.doubleClicked.connect(self._on_edit)

    # ------------------------------------------------------------------ #
    # Public API (called from MainWindow via signals)                     #
    # ------------------------------------------------------------------ #

    def load_profile(self, profile: Profile | None) -> None:
        self._profile = profile
        name = profile.name if profile else "(none selected)"
        self.profile_label.setText(name)
        self._refresh_table()

    def refresh_profiles(self) -> None:
        """Called when profiles list changes; re-load current profile if still valid."""
        if self._profile:
            updated = self.pm.get(self._profile.id)
            self.load_profile(updated)

    # ------------------------------------------------------------------ #
    # Private                                                              #
    # ------------------------------------------------------------------ #

    def _refresh_table(self) -> None:
        self.table.setRowCount(0)
        if not self._profile:
            return
        for rule in self._profile.rules:
            self._append_row(rule)

    def _append_row(self, rule: Rule) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [
            str(rule.priority),
            rule.pattern,
            rule.replacement,
            rule.mode,
            "Yes" if rule.case_sensitive else "No",
            "Yes" if rule.whole_word else "No",
            "Yes" if rule.enabled else "No",
        ]
        for col, val in enumerate(values):
            item = QTableWidgetItem(val)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col != 1 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            if not rule.enabled:
                item.setForeground(Qt.GlobalColor.gray)
            self.table.setItem(row, col, item)

    def _selected_row(self) -> int:
        rows = self.table.selectedItems()
        return self.table.currentRow() if rows else -1

    def _save_profile(self) -> None:
        if self._profile:
            self.pm.save(self._profile)

    def _on_add(self) -> None:
        if not self._profile:
            QMessageBox.warning(self, "No Profile", "Select a profile in the Profiles tab first.")
            return
        dlg = RuleDialog(parent=self)
        if dlg.exec():
            rule = dlg.get_rule()
            self._profile.rules.append(rule)
            self._save_profile()
            self._refresh_table()

    def _on_edit(self) -> None:
        row = self._selected_row()
        if row < 0 or not self._profile:
            return
        rule = self._profile.rules[row]
        dlg = RuleDialog(rule=rule, parent=self)
        if dlg.exec():
            updated = dlg.get_rule()
            self._profile.rules[row] = updated
            self._save_profile()
            self._refresh_table()

    def _on_delete(self) -> None:
        row = self._selected_row()
        if row < 0 or not self._profile:
            return
        rule = self._profile.rules[row]
        reply = QMessageBox.question(
            self, "Delete Rule",
            f"Delete rule for pattern '{rule.pattern}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            del self._profile.rules[row]
            self._save_profile()
            self._refresh_table()

    def _on_toggle(self) -> None:
        row = self._selected_row()
        if row < 0 or not self._profile:
            return
        rule = self._profile.rules[row]
        rule.enabled = not rule.enabled
        self._save_profile()
        self._refresh_table()
        self.table.selectRow(row)

    def _on_move_up(self) -> None:
        row = self._selected_row()
        if row > 0 and self._profile:
            rules = self._profile.rules
            rules[row], rules[row - 1] = rules[row - 1], rules[row]
            self._save_profile()
            self._refresh_table()
            self.table.selectRow(row - 1)

    def _on_move_down(self) -> None:
        row = self._selected_row()
        if self._profile and 0 <= row < len(self._profile.rules) - 1:
            rules = self._profile.rules
            rules[row], rules[row + 1] = rules[row + 1], rules[row]
            self._save_profile()
            self._refresh_table()
            self.table.selectRow(row + 1)
