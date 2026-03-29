"""
Processing Tab — select files/folders, choose a profile, run replacements.
"""
from __future__ import annotations

import concurrent.futures
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal, QThread, QObject
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QPushButton, QLineEdit, QLabel, QCheckBox, QComboBox,
    QFileDialog, QProgressBar, QRadioButton, QButtonGroup,
    QMessageBox, QSplitter, QTextEdit,
)

from core.file_scanner import FileScanner
from core.profile_manager import ProfileManager
from core.replacement_engine import apply_profile, EngineResult
from core.report_exporter import ReportExporter, FileReport
from core.preview_engine import generate_preview
from handlers import txt_handler, docx_handler, pdf_handler
from utils.file_utils import resolve_output_path
from utils.logger import get_logger

log = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Worker                                                                       #
# --------------------------------------------------------------------------- #

class _ProcessWorker(QObject):
    """Runs file processing in a background thread."""

    progress = Signal(int)         # 0-100
    file_done = Signal(str, str)   # filename, status message
    finished = Signal(object)      # ReportExporter

    def __init__(
        self,
        files: list[Path],
        profile,
        output_dir: Optional[Path],
        overwrite: bool,
        pdf_output_mode: str,
        normalize_unicode: bool,
    ) -> None:
        super().__init__()
        self.files = files
        self.profile = profile
        self.output_dir = output_dir
        self.overwrite = overwrite
        self.pdf_output_mode = pdf_output_mode
        self.normalize_unicode = normalize_unicode
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        exporter = ReportExporter()
        total = len(self.files)

        for idx, file_path in enumerate(self.files):
            if self._cancelled:
                break
            try:
                self._process_file(file_path, exporter)
            except Exception as exc:
                log.error("Unhandled error processing '%s': %s", file_path, exc)
                exporter.add(FileReport(
                    file_path=str(file_path),
                    status="error",
                    error_message=str(exc),
                ))
                self.file_done.emit(str(file_path), f"ERROR: {exc}")
            pct = int((idx + 1) / total * 100)
            self.progress.emit(pct)

        self.finished.emit(exporter)

    def _process_file(self, path: Path, exporter: ReportExporter) -> None:
        ext = path.suffix.lower()
        dest = resolve_output_path(path, self.output_dir, self.overwrite)

        def replacer(text: str) -> str:
            result: EngineResult = apply_profile(
                text,
                self.profile,
                normalize_unicode=self.normalize_unicode,
            )
            return result.modified

        if ext == ".txt":
            content = txt_handler.read(path)
            result = apply_profile(content, self.profile, normalize_unicode=self.normalize_unicode)
            txt_handler.write(dest, result.modified)
            n = result.total_replacements
        elif ext == ".docx":
            n = docx_handler.apply_replacer(path, replacer, dest)
            result = None
        elif ext == ".pdf":
            pdf_dest = dest.with_suffix(
                ".txt" if self.pdf_output_mode == "txt" else
                ".docx" if self.pdf_output_mode == "docx" else
                ".pdf"
            )
            pdf_handler.apply_replacer(
                path, replacer, pdf_dest,
                output_mode=self.pdf_output_mode,
            )
            n = 0  # count unavailable for PDF rebuild mode
        else:
            self.file_done.emit(str(path), "SKIPPED (unsupported format)")
            exporter.add(FileReport(file_path=str(path), status="skipped"))
            return

        triggered = []
        if result is not None:
            triggered = [rr.rule.pattern for rr in result.rule_results if rr.count]

        exporter.add(FileReport(
            file_path=str(path),
            status="ok",
            replacements=n,
            rules_triggered=triggered,
        ))
        self.file_done.emit(str(path), f"OK — {n} replacement(s)")


# --------------------------------------------------------------------------- #
# Tab widget                                                                   #
# --------------------------------------------------------------------------- #

class ProcessingTab(QWidget):
    log_message = Signal(str)

    def __init__(self, profile_manager: ProfileManager, parent=None) -> None:
        super().__init__(parent)
        self.profile_manager = profile_manager
        self._worker: Optional[_ProcessWorker] = None
        self._thread: Optional[QThread] = None
        self._build_ui()

    # ------------------------------------------------------------------ #
    # UI                                                                   #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # -- Input group --------------------------------------------------
        input_group = QGroupBox("Input")
        ig_layout = QVBoxLayout(input_group)

        file_row = QHBoxLayout()
        self.input_path_edit = QLineEdit()
        self.input_path_edit.setPlaceholderText("File or folder path…")
        file_row.addWidget(self.input_path_edit)
        btn_file = QPushButton("File…")
        btn_file.clicked.connect(self._pick_file)
        btn_folder = QPushButton("Folder…")
        btn_folder.clicked.connect(self._pick_folder)
        file_row.addWidget(btn_file)
        file_row.addWidget(btn_folder)
        ig_layout.addLayout(file_row)

        self.recursive_cb = QCheckBox("Recursive (include sub-folders)")
        ig_layout.addWidget(self.recursive_cb)
        root.addWidget(input_group)

        # -- Profile group ------------------------------------------------
        profile_group = QGroupBox("Profile")
        pg_layout = QHBoxLayout(profile_group)
        pg_layout.addWidget(QLabel("Active profile:"))
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(200)
        pg_layout.addWidget(self.profile_combo)
        pg_layout.addStretch()
        root.addWidget(profile_group)
        self.refresh_profiles()

        # -- Output group -------------------------------------------------
        output_group = QGroupBox("Output")
        og_layout = QVBoxLayout(output_group)

        mode_row = QHBoxLayout()
        self.rb_overwrite = QRadioButton("Overwrite original")
        self.rb_output_dir = QRadioButton("Save to folder:")
        self.rb_overwrite.setChecked(True)
        mode_row.addWidget(self.rb_overwrite)
        mode_row.addWidget(self.rb_output_dir)
        og_layout.addLayout(mode_row)

        out_dir_row = QHBoxLayout()
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText("Output folder…")
        self.output_dir_edit.setEnabled(False)
        out_dir_row.addWidget(self.output_dir_edit)
        btn_out_dir = QPushButton("Browse…")
        btn_out_dir.clicked.connect(self._pick_output_dir)
        out_dir_row.addWidget(btn_out_dir)
        og_layout.addLayout(out_dir_row)

        self.rb_output_dir.toggled.connect(self.output_dir_edit.setEnabled)
        self.rb_output_dir.toggled.connect(btn_out_dir.setEnabled)
        btn_out_dir.setEnabled(False)

        # PDF mode
        pdf_row = QHBoxLayout()
        pdf_row.addWidget(QLabel("PDF output mode:"))
        self.pdf_mode_combo = QComboBox()
        self.pdf_mode_combo.addItems(["txt", "docx", "pdf (experimental)"])
        pdf_row.addWidget(self.pdf_mode_combo)
        pdf_row.addStretch()
        og_layout.addLayout(pdf_row)

        self.normalize_cb = QCheckBox("Normalize Unicode (NFC) before processing")
        og_layout.addWidget(self.normalize_cb)

        root.addWidget(output_group)

        # -- Action buttons -----------------------------------------------
        btn_row = QHBoxLayout()
        self.btn_preview = QPushButton("Preview")
        self.btn_preview.setFixedHeight(36)
        self.btn_run = QPushButton("Run")
        self.btn_run.setFixedHeight(36)
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setFixedHeight(36)
        self.btn_cancel.setEnabled(False)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_preview)
        btn_row.addWidget(self.btn_run)
        btn_row.addWidget(self.btn_cancel)
        root.addLayout(btn_row)

        self.btn_preview.clicked.connect(self._on_preview)
        self.btn_run.clicked.connect(self._on_run)
        self.btn_cancel.clicked.connect(self._on_cancel)

        # -- Progress & log -----------------------------------------------
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        root.addWidget(self.progress_bar)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(160)
        root.addWidget(self.log_view)

    # ------------------------------------------------------------------ #
    # Slots                                                                #
    # ------------------------------------------------------------------ #

    def refresh_profiles(self) -> None:
        current = self.profile_combo.currentText()
        self.profile_combo.clear()
        for p in self.profile_manager.all_profiles():
            self.profile_combo.addItem(p.name, p.id)
        # Restore previous selection if possible
        idx = self.profile_combo.findText(current)
        if idx >= 0:
            self.profile_combo.setCurrentIndex(idx)

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select File", "",
            "Supported Files (*.txt *.docx *.pdf);;All Files (*)"
        )
        if path:
            self.input_path_edit.setText(path)

    def _pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self.input_path_edit.setText(folder)

    def _pick_output_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_dir_edit.setText(folder)

    def _get_profile(self):
        profile_id = self.profile_combo.currentData()
        if not profile_id:
            return None
        return self.profile_manager.get(profile_id)

    def _get_files(self) -> list[Path]:
        raw = self.input_path_edit.text().strip()
        if not raw:
            return []
        root = Path(raw)
        scanner = FileScanner(root, recursive=self.recursive_cb.isChecked())
        return scanner.scan()

    def _on_preview(self) -> None:
        profile = self._get_profile()
        if not profile:
            QMessageBox.warning(self, "No Profile", "Please select a profile.")
            return
        files = self._get_files()
        if not files:
            QMessageBox.warning(self, "No Files", "No supported files found at the given path.")
            return

        # Preview only the first file
        path = files[0]
        ext = path.suffix.lower()
        try:
            if ext == ".txt":
                text = txt_handler.read(path)
            elif ext == ".docx":
                text = docx_handler.read(path)
            elif ext == ".pdf":
                text = pdf_handler.read(path)
            else:
                QMessageBox.warning(self, "Unsupported", f"Cannot preview {ext} files.")
                return
        except Exception as exc:
            QMessageBox.critical(self, "Read Error", str(exc))
            return

        preview = generate_preview(
            text, profile,
            normalize_unicode=self.normalize_cb.isChecked()
        )
        self._show_preview_dialog(path, preview)

    def _show_preview_dialog(self, path: Path, preview) -> None:
        from ui.preview_dialog import PreviewDialog
        dlg = PreviewDialog(path, preview, parent=self)
        dlg.exec()

    def _on_run(self) -> None:
        profile = self._get_profile()
        if not profile:
            QMessageBox.warning(self, "No Profile", "Please select a profile.")
            return
        files = self._get_files()
        if not files:
            QMessageBox.warning(self, "No Files", "No supported files found.")
            return

        output_dir = None
        if self.rb_output_dir.isChecked():
            raw = self.output_dir_edit.text().strip()
            if not raw:
                QMessageBox.warning(self, "No Output Folder", "Please select an output folder.")
                return
            output_dir = Path(raw)

        pdf_mode_text = self.pdf_mode_combo.currentText()
        pdf_mode = "pdf" if "pdf" in pdf_mode_text else pdf_mode_text

        self._worker = _ProcessWorker(
            files=files,
            profile=profile,
            output_dir=output_dir,
            overwrite=self.rb_overwrite.isChecked(),
            pdf_output_mode=pdf_mode,
            normalize_unicode=self.normalize_cb.isChecked(),
        )
        self._thread = QThread()
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.progress_bar.setValue)
        self._worker.file_done.connect(self._on_file_done)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)

        self.btn_run.setEnabled(False)
        self.btn_preview.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.log_view.clear()
        self.progress_bar.setValue(0)

        self._thread.start()

    def _on_cancel(self) -> None:
        if self._worker:
            self._worker.cancel()
        self._set_running(False)

    def _on_file_done(self, path: str, status: str) -> None:
        msg = f"{Path(path).name}: {status}"
        self.log_view.append(msg)
        self.log_message.emit(msg)

    def _on_finished(self, exporter) -> None:
        self._set_running(False)
        json_path = exporter.export_json()
        csv_path = exporter.export_csv()
        self.log_view.append(f"\nReport saved: {json_path.name}")
        self.log_message.emit(f"Processing complete. Report: {json_path}")
        QMessageBox.information(
            self, "Done",
            f"Processing complete.\nJSON report: {json_path}\nCSV report: {csv_path}"
        )

    def _set_running(self, running: bool) -> None:
        self.btn_run.setEnabled(not running)
        self.btn_preview.setEnabled(not running)
        self.btn_cancel.setEnabled(running)
