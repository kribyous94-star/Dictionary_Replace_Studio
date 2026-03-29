"""
Rule Dialog — modal form for creating/editing a single Rule.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLineEdit,
    QComboBox, QCheckBox, QSpinBox, QVBoxLayout, QLabel,
    QMessageBox,
)

from models.rule import Rule


class RuleDialog(QDialog):
    """Modal dialog for creating or editing a :class:`~models.Rule`."""

    def __init__(self, rule: Optional[Rule] = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Rule" if rule else "Add Rule")
        self.setMinimumWidth(460)
        self._rule = rule
        self._build_ui()
        if rule:
            self._populate(rule)

    # ------------------------------------------------------------------ #
    # UI                                                                   #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.pattern_edit = QLineEdit()
        self.pattern_edit.setPlaceholderText("Text or regex pattern…")
        form.addRow("Pattern:", self.pattern_edit)

        self.replacement_edit = QLineEdit()
        self.replacement_edit.setPlaceholderText("Replacement text…")
        form.addRow("Replacement:", self.replacement_edit)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["literal", "regex"])
        form.addRow("Mode:", self.mode_combo)

        self.case_cb = QCheckBox("Case sensitive")
        self.case_cb.setChecked(True)
        form.addRow("", self.case_cb)

        self.whole_word_cb = QCheckBox("Whole word only")
        form.addRow("", self.whole_word_cb)

        self.enabled_cb = QCheckBox("Enabled")
        self.enabled_cb.setChecked(True)
        form.addRow("", self.enabled_cb)

        self.priority_spin = QSpinBox()
        self.priority_spin.setRange(1, 9999)
        self.priority_spin.setValue(1)
        form.addRow("Priority:", self.priority_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _populate(self, rule: Rule) -> None:
        self.pattern_edit.setText(rule.pattern)
        self.replacement_edit.setText(rule.replacement)
        self.mode_combo.setCurrentText(rule.mode)
        self.case_cb.setChecked(rule.case_sensitive)
        self.whole_word_cb.setChecked(rule.whole_word)
        self.enabled_cb.setChecked(rule.enabled)
        self.priority_spin.setValue(rule.priority)

    # ------------------------------------------------------------------ #
    # Slots                                                                #
    # ------------------------------------------------------------------ #

    def _on_accept(self) -> None:
        rule = self.get_rule()
        errors = rule.validate()
        if errors:
            QMessageBox.warning(self, "Validation Error", "\n".join(errors))
            return
        self.accept()

    # ------------------------------------------------------------------ #
    # Public                                                               #
    # ------------------------------------------------------------------ #

    def get_rule(self) -> Rule:
        """Return a :class:`Rule` built from the current form values."""
        return Rule(
            pattern=self.pattern_edit.text(),
            replacement=self.replacement_edit.text(),
            mode=self.mode_combo.currentText(),
            case_sensitive=self.case_cb.isChecked(),
            whole_word=self.whole_word_cb.isChecked(),
            enabled=self.enabled_cb.isChecked(),
            priority=self.priority_spin.value(),
        )
