"""
Profiles Tab — create, rename, duplicate, delete, import and export profiles.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QInputDialog, QMessageBox, QFileDialog, QLabel,
)

from core.profile_manager import ProfileManager
from models.profile import Profile
from utils.logger import get_logger

log = get_logger(__name__)


class ProfilesTab(QWidget):
    """Manage the set of available replacement profiles."""

    # Emitted with the selected Profile (or None)
    profile_selected = Signal(object)
    # Emitted whenever the profile list changes
    profiles_changed = Signal()

    def __init__(self, profile_manager: ProfileManager, parent=None) -> None:
        super().__init__(parent)
        self.pm = profile_manager
        self._build_ui()
        self._refresh_list()

    # ------------------------------------------------------------------ #
    # UI                                                                   #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)

        # Left: list
        left = QVBoxLayout()
        left.addWidget(QLabel("Profiles"))
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_selection_changed)
        left.addWidget(self.list_widget)
        root.addLayout(left, stretch=1)

        # Right: buttons
        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)

        self.btn_create = QPushButton("Create")
        self.btn_rename = QPushButton("Rename")
        self.btn_duplicate = QPushButton("Duplicate")
        self.btn_delete = QPushButton("Delete")
        self.btn_import = QPushButton("Import…")
        self.btn_export = QPushButton("Export…")

        for btn in (
            self.btn_create, self.btn_rename, self.btn_duplicate,
            self.btn_delete, self.btn_import, self.btn_export,
        ):
            btn.setFixedWidth(110)
            btn_col.addWidget(btn)

        btn_col.addStretch()
        root.addLayout(btn_col)

        self.btn_create.clicked.connect(self._on_create)
        self.btn_rename.clicked.connect(self._on_rename)
        self.btn_duplicate.clicked.connect(self._on_duplicate)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_import.clicked.connect(self._on_import)
        self.btn_export.clicked.connect(self._on_export)

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def _refresh_list(self) -> None:
        current_id = self._selected_id()
        self.list_widget.clear()
        for profile in self.pm.all_profiles():
            item = QListWidgetItem(profile.name)
            item.setData(0x100, profile.id)   # Qt.UserRole
            self.list_widget.addItem(item)
        # Restore selection
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(0x100) == current_id:
                self.list_widget.setCurrentRow(i)
                break

    def _selected_id(self) -> str | None:
        item = self.list_widget.currentItem()
        return item.data(0x100) if item else None

    def _selected_profile(self) -> Profile | None:
        pid = self._selected_id()
        return self.pm.get(pid) if pid else None

    # ------------------------------------------------------------------ #
    # Slots                                                                #
    # ------------------------------------------------------------------ #

    def _on_selection_changed(self, current, _previous) -> None:
        if current:
            profile = self.pm.get(current.data(0x100))
            self.profile_selected.emit(profile)

    def _on_create(self) -> None:
        name, ok = QInputDialog.getText(self, "New Profile", "Profile name:")
        if not ok or not name.strip():
            return
        name = name.strip()
        if self.pm.get_by_name(name):
            QMessageBox.warning(self, "Duplicate", f"A profile named '{name}' already exists.")
            return
        profile = Profile(name=name)
        self.pm.save(profile)
        self._refresh_list()
        self.profiles_changed.emit()
        log.info("Created profile '%s'", name)

    def _on_rename(self) -> None:
        profile = self._selected_profile()
        if not profile:
            QMessageBox.warning(self, "No Selection", "Select a profile to rename.")
            return
        name, ok = QInputDialog.getText(
            self, "Rename Profile", "New name:", text=profile.name
        )
        if not ok or not name.strip():
            return
        profile.name = name.strip()
        self.pm.save(profile)
        self._refresh_list()
        self.profiles_changed.emit()

    def _on_duplicate(self) -> None:
        profile = self._selected_profile()
        if not profile:
            QMessageBox.warning(self, "No Selection", "Select a profile to duplicate.")
            return
        clone = self.pm.duplicate(profile.id)
        self._refresh_list()
        self.profiles_changed.emit()
        log.info("Duplicated profile '%s' → '%s'", profile.name, clone.name)

    def _on_delete(self) -> None:
        profile = self._selected_profile()
        if not profile:
            QMessageBox.warning(self, "No Selection", "Select a profile to delete.")
            return
        reply = QMessageBox.question(
            self, "Delete Profile",
            f"Delete '{profile.name}'? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.pm.delete(profile.id)
            self._refresh_list()
            self.profiles_changed.emit()

    def _on_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Profile", "", "JSON Files (*.json)"
        )
        if not path:
            return
        try:
            profile = self.pm.import_from_file(Path(path))
            self._refresh_list()
            self.profiles_changed.emit()
            QMessageBox.information(self, "Imported", f"Profile '{profile.name}' imported.")
        except Exception as exc:
            QMessageBox.critical(self, "Import Error", str(exc))

    def _on_export(self) -> None:
        profile = self._selected_profile()
        if not profile:
            QMessageBox.warning(self, "No Selection", "Select a profile to export.")
            return
        dest, _ = QFileDialog.getSaveFileName(
            self, "Export Profile", f"{profile.name}.json", "JSON Files (*.json)"
        )
        if not dest:
            return
        try:
            self.pm.export_to_file(profile.id, Path(dest))
            QMessageBox.information(self, "Exported", f"Profile saved to:\n{dest}")
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))
