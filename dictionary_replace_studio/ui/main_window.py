"""
Main application window — hosts the tab bar and shared state.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QStatusBar,
    QWidget,
    QVBoxLayout,
)

from core.profile_manager import ProfileManager
from ui.tabs.processing_tab import ProcessingTab
from ui.tabs.profiles_tab import ProfilesTab
from ui.tabs.dictionary_tab import DictionaryTab
from ui.tabs.logs_tab import LogsTab
from utils.logger import get_logger

log = get_logger(__name__)


class MainWindow(QMainWindow):
    """Top-level window."""

    def __init__(self, profile_manager: ProfileManager, parent=None) -> None:
        super().__init__(parent)
        self.profile_manager = profile_manager

        self.setWindowTitle("Dictionary Replace Studio")
        self.resize(1100, 720)
        self.setMinimumSize(800, 500)

        self._build_ui()
        log.info("Main window initialised.")

    # ------------------------------------------------------------------ #
    # UI construction                                                      #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        root_layout.addWidget(self.tabs)

        # Instantiate tabs (they share the profile_manager)
        self.processing_tab = ProcessingTab(self.profile_manager)
        self.profiles_tab = ProfilesTab(self.profile_manager)
        self.dictionary_tab = DictionaryTab(self.profile_manager)
        self.logs_tab = LogsTab()

        self.tabs.addTab(self.processing_tab, "⚙  Processing")
        self.tabs.addTab(self.profiles_tab, "📂  Profiles")
        self.tabs.addTab(self.dictionary_tab, "📖  Dictionary")
        self.tabs.addTab(self.logs_tab, "📋  Logs")

        # Cross-tab signals
        self.profiles_tab.profile_selected.connect(self.dictionary_tab.load_profile)
        self.profiles_tab.profiles_changed.connect(self.processing_tab.refresh_profiles)
        self.profiles_tab.profiles_changed.connect(self.dictionary_tab.refresh_profiles)
        self.processing_tab.log_message.connect(self.logs_tab.append_message)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready.")
