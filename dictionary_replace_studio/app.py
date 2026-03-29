"""
Application bootstrap — initialises PySide6, applies the stylesheet,
and opens the main window.
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from core.profile_manager import ProfileManager
from ui.main_window import MainWindow
from utils.logger import configure_logging, get_logger

log = get_logger(__name__)

_DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
QTabWidget::pane {
    border: 1px solid #45475a;
}
QTabBar::tab {
    background: #313244;
    color: #cdd6f4;
    padding: 6px 18px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #89b4fa;
    color: #1e1e2e;
}
QGroupBox {
    border: 1px solid #45475a;
    border-radius: 6px;
    margin-top: 10px;
    padding: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #89b4fa;
}
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px 12px;
}
QPushButton:hover {
    background-color: #45475a;
}
QPushButton:pressed {
    background-color: #89b4fa;
    color: #1e1e2e;
}
QPushButton:disabled {
    color: #6c7086;
}
QLineEdit, QTextEdit, QComboBox, QSpinBox {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 3px;
}
QTableWidget {
    background-color: #181825;
    color: #cdd6f4;
    gridline-color: #45475a;
    border: 1px solid #45475a;
}
QTableWidget::item:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}
QHeaderView::section {
    background-color: #313244;
    color: #89b4fa;
    border: 1px solid #45475a;
    padding: 4px;
}
QListWidget {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
}
QListWidget::item:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}
QProgressBar {
    background-color: #181825;
    border: 1px solid #45475a;
    border-radius: 4px;
    text-align: center;
    color: #cdd6f4;
}
QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 3px;
}
QCheckBox, QRadioButton {
    color: #cdd6f4;
}
QStatusBar {
    background-color: #181825;
    color: #6c7086;
}
QDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background: #181825;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #45475a;
    border-radius: 5px;
}
"""


def run() -> int:
    """Initialise and run the application. Returns exit code."""
    configure_logging()
    log.info("Starting Dictionary Replace Studio…")

    app = QApplication(sys.argv)
    app.setApplicationName("Dictionary Replace Studio")
    app.setOrganizationName("DRS")
    app.setStyleSheet(_DARK_STYLESHEET)

    profile_manager = ProfileManager()
    window = MainWindow(profile_manager)
    window.show()

    log.info("Application window shown.")
    return app.exec()
