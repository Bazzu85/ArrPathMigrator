from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from database.sqlite_manager import SQLiteManager
from models.models import AnalysisResult, MigrationTemplate
from services.config_service import ConfigService
from services.localization_service import LocalizationService
from services.logging_service import LoggingService
from services.migration_service import MigrationWorker
from services.resource_service import ResourceService
from services.template_service import TemplateService
from ui.data_viewer import DataViewer
from ui.database_browser import DatabaseBrowser
from ui.log_viewer import LogViewer
from ui.migration_panel import MigrationPanel
from ui.settings_dialog import SettingsDialog
from ui.template_editor import TemplateEditor


class MainWindow(QMainWindow):
    def __init__(self, localization: LocalizationService) -> None:
        super().__init__()
        self.writable_base = ResourceService.writable_base_path()
        self.config_path = self.writable_base / "config" / "config.json"
        self.templates_path = self.writable_base / "templates"
        self.logs_path = self.writable_base / "logs"

        self.config_service = ConfigService(self.config_path)
        self.config = self.config_service.load()
        localization.load(self.config.language)
        self.localization = localization

        self.templates_path.mkdir(parents=True, exist_ok=True)
        self.logs_path.mkdir(parents=True, exist_ok=True)
        self.template_service = TemplateService(self.templates_path)
        self.logging_service = LoggingService(self.logs_path, self.config.log_level)
        self.manager = SQLiteManager()
        self.database_path: Path | None = None
        self.worker: MigrationWorker | None = None

        self.setWindowTitle(localization.t("app_title"))
        self.resize(1400, 850)
        self._apply_theme()
        self.setWindowIcon(
            QIcon(str(ResourceService.resource_path("resources", "pathmigrator.png")))
        )
        self._build_ui()
        self._connect_signals()

        self.templates_path.mkdir(parents=True, exist_ok=True)
        self._ensure_default_templates()
        self.template_editor.refresh_templates()

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #17191c; color: #e8eaed; }
            QGroupBox { border: 1px solid #34383f; border-radius: 6px;
                        margin-top: 8px; padding-top: 8px; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; }
            QPushButton { background: #2b3036; border: 1px solid #454b55;
                          border-radius: 5px; padding: 7px 10px; }
            QPushButton:hover { background: #373d45; }
            QPushButton:pressed { background: #1f6aa5; }
            QLineEdit, QListWidget, QTreeWidget, QTableView, QPlainTextEdit, QComboBox {
                background: #22252a; border: 1px solid #3a3f46;
                selection-background-color: #1f6aa5;
            }
            QHeaderView::section { background: #262a30; padding: 5px;
                                   border: 1px solid #3a3f46; }
            QSplitter::handle { background: #34383f; }
            """
        )

    def _build_ui(self) -> None:
        toolbar = self.addToolBar("Toolbar")
        open_action = QAction(self.localization.t("open_database"), self)
        open_action.triggered.connect(self.open_database)
        close_action = QAction(self.localization.t("close_database"), self)
        close_action.triggered.connect(self.close_database)
        settings_action = QAction(self.localization.t("settings"), self)
        settings_action.triggered.connect(self.open_settings)
        toolbar.addAction(open_action)
        toolbar.addAction(close_action)
        toolbar.addSeparator()
        toolbar.addAction(settings_action)

        central = QWidget()
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(6, 6, 6, 6)

        template_box = QGroupBox(self.localization.t("template"))
        template_layout = QVBoxLayout(template_box)
        self.template_editor = TemplateEditor(self.localization, self.template_service)
        template_layout.addWidget(self.template_editor)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.database_browser = DatabaseBrowser(self.localization)
        self.database_browser.set_manager(self.manager)
        browser_box = QGroupBox(self.localization.t("database"))
        browser_layout = QVBoxLayout(browser_box)
        browser_layout.addWidget(self.database_browser)

        self.data_viewer = DataViewer(self.localization)
        data_box = QGroupBox(self.localization.t("data_viewer"))
        data_layout = QVBoxLayout(data_box)
        data_layout.addWidget(self.data_viewer)

        self.migration_panel = MigrationPanel(self.localization)
        migration_box = QGroupBox(self.localization.t("migration"))
        migration_layout = QVBoxLayout(migration_box)
        migration_layout.addWidget(self.migration_panel)

        main_splitter.addWidget(browser_box)
        main_splitter.addWidget(data_box)
        main_splitter.addWidget(migration_box)
        main_splitter.setSizes([260, 660, 380])

        operations = QHBoxLayout()
        self.analyze_button = QPushButton(self.localization.t("analyze"))
        self.start_button = QPushButton(self.localization.t("start_migration"))
        self.stop_button = QPushButton(self.localization.t("stop_migration"))
        self.stop_button.setEnabled(False)
        operations.addWidget(self.analyze_button)
        operations.addWidget(self.start_button)
        operations.addWidget(self.stop_button)

        log_box = QGroupBox(self.localization.t("live_log"))
        log_layout = QVBoxLayout(log_box)
        self.log_viewer = LogViewer()
        log_layout.addWidget(self.log_viewer)

        root_layout.addWidget(template_box)
        root_layout.addWidget(main_splitter, 3)
        root_layout.addLayout(operations)
        root_layout.addWidget(log_box, 1)
        self.setCentralWidget(central)
        self.log_viewer.append_entry("info", "Application started")

    def _connect_signals(self) -> None:
        self.database_browser.table_selected.connect(self.data_viewer.show_table)
        self.database_browser.column_selected.connect(self.migration_panel.add_target_value)
        self.analyze_button.clicked.connect(self.analyze)
        self.start_button.clicked.connect(self.start_migration)
        self.stop_button.clicked.connect(self.stop_migration)

        self.template_editor.new_button.clicked.connect(self.new_template)
        self.template_editor.load_button.clicked.connect(self.load_template)
        self.template_editor.save_button.clicked.connect(self.save_template)
        self.template_editor.rename_button.clicked.connect(self.rename_template)
        self.template_editor.duplicate_button.clicked.connect(self.duplicate_template)
        self.template_editor.delete_button.clicked.connect(self.delete_template)
        self.template_editor.export_button.clicked.connect(self.export_template)
        self.template_editor.import_button.clicked.connect(self.import_template)

    def open_database(self) -> None:
        path_text, _ = QFileDialog.getOpenFileName(
            self,
            self.localization.t("select_database"),
            "",
            "SQLite databases (*.db *.sqlite *.sqlite3);;All files (*.*)",
        )
        if not path_text:
            return
        try:
            path = Path(path_text)
            self.manager.open(path)
            self.database_path = path
            self.database_browser.set_manager(self.manager)
            self.data_viewer.set_manager(self.manager)
            self.setWindowTitle(f"{self.localization.t('app_title')} - {path}")
            self.log_viewer.append_entry("info", f"Opening database: {path}")
            self.logging_service.info(f"Opened database: {path}")
        except sqlite3.Error as exc:
            self._show_error(self.localization.t("invalid_database"), exc)

    def close_database(self) -> None:
        self.manager.close()
        self.database_path = None
        self.database_browser.set_manager(None)
        self.data_viewer.set_manager(None)
        self.setWindowTitle(self.localization.t("app_title"))

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.localization, self.config)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.config = dialog.value()
        self.config_service.save(self.config)
        self.localization.load(self.config.language)
        self.setWindowTitle(self.localization.t("app_title"))
        self.template_editor.refresh_templates()
        QMessageBox.information(
            self,
            self.localization.t("settings"),
            "Language changed. Some labels may require reopening the application.",
        )

    def current_template(self) -> MigrationTemplate:
        return MigrationTemplate(
            name=self.template_editor.combo.currentText() or "Untitled",
            targets=list(self.migration_panel.targets),
            path_mappings=list(self.migration_panel.mappings),
        )

    def new_template(self) -> None:
        name, accepted = QInputDialog.getText(
            self,
            self.localization.t("new"),
            "Template name:",
        )
        if not accepted or not name.strip():
            return
        template = MigrationTemplate(name=name.strip())
        saved = self.template_service.save(template)
        self.template_editor.refresh_templates()
        self.template_editor.combo.setCurrentText(saved.stem)
        self.migration_panel.targets = []
        self.migration_panel.mappings = []
        self.migration_panel.refresh_targets()
        self.migration_panel.refresh_mappings()

    def save_template(self) -> None:
        template = self.current_template()
        path = self.template_editor.get_selected_path()
        try:
            saved = self.template_service.save(template, path)
            self.template_editor.refresh_templates()
            self.template_editor.combo.setCurrentText(saved.stem)
            self.log_viewer.append_entry("success", f"Template saved: {saved}")
            self.logging_service.info(f"Saved template: {saved}")
        except (OSError, ValueError) as exc:
            self._show_error("Could not save template", exc)

    def load_template(self) -> None:
        path = self.template_editor.get_selected_path()
        if path is None:
            return
        try:
            template = self.template_service.load(path)
            self.migration_panel.targets = list(template.targets)
            self.migration_panel.mappings = list(template.path_mappings)
            self.migration_panel.refresh_targets()
            self.migration_panel.refresh_mappings()
            self.log_viewer.append_entry("info", f"Template loaded: {template.name}")
        except (OSError, ValueError) as exc:
            self._show_error("Invalid template", exc)

    def rename_template(self) -> None:
        path = self.template_editor.get_selected_path()
        if path is None:
            return
        name, accepted = QInputDialog.getText(
            self, self.localization.t("rename"), "Template name:", text=path.stem
        )
        if accepted and name.strip():
            template = self.template_service.load(path)
            template.name = name.strip()
            saved = self.template_service.save(template)
            path.unlink(missing_ok=True)
            self.template_editor.refresh_templates()
            self.template_editor.combo.setCurrentText(saved.stem)

    def duplicate_template(self) -> None:
        path = self.template_editor.get_selected_path()
        if path is None:
            return
        saved = self.template_service.duplicate(path)
        self.template_editor.refresh_templates()
        self.template_editor.combo.setCurrentText(saved.stem)

    def delete_template(self) -> None:
        path = self.template_editor.get_selected_path()
        if path is None:
            return
        answer = QMessageBox.question(
            self,
            self.localization.t("delete"),
            f"Delete {path.name}?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.template_service.delete(path)
            self.template_editor.refresh_templates()

    def export_template(self) -> None:
        template = self.current_template()
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            self.localization.t("export"),
            f"{template.name}.json",
            "JSON files (*.json)",
        )
        if not path_text:
            return
        try:
            saved = self.template_service.save(template, Path(path_text))
            self.log_viewer.append_entry("success", f"Template exported: {saved}")
        except (OSError, ValueError) as exc:
            self._show_error("Could not export template", exc)

    def import_template(self) -> None:
        path_text, _ = QFileDialog.getOpenFileName(
            self,
            self.localization.t("import"),
            "",
            "JSON files (*.json)",
        )
        if not path_text:
            return
        try:
            source = Path(path_text)
            template = self.template_service.load(source)
            saved = self.template_service.save(template)
            self.template_editor.refresh_templates()
            self.template_editor.combo.setCurrentText(saved.stem)
            self.migration_panel.targets = list(template.targets)
            self.migration_panel.mappings = list(template.path_mappings)
            self.migration_panel.refresh_targets()
            self.migration_panel.refresh_mappings()
            self.log_viewer.append_entry("success", f"Template imported: {saved}")
        except (OSError, ValueError) as exc:
            self._show_error("Invalid template", exc)

    def _ensure_default_templates(self) -> None:
        bundled = ResourceService.resource_path("templates")
        if not bundled.exists():
            return
        for source in bundled.glob("*.json"):
            destination = self.templates_path / source.name
            if not destination.exists():
                destination.write_bytes(source.read_bytes())

    def analyze(self) -> None:
        self._run_worker(analyze_only=True)

    def start_migration(self) -> None:
        if self.database_path is None:
            QMessageBox.warning(
                self,
                self.localization.t("no_database"),
                self.localization.t("select_database"),
            )
            return
        template = self.current_template()
        if not template.targets or not template.path_mappings:
            QMessageBox.warning(
                self,
                self.localization.t("error"),
                "Configure at least one target and one path mapping.",
            )
            return

        lines = [
            f"Database: {self.database_path}",
            f"Template: {template.name}",
            "Targets:",
        ] + [f"- {item.table}.{item.column}" for item in template.targets]
        lines.append("Path mappings:")
        lines.extend(f"- {item.old_path} -> {item.new_path}" for item in template.path_mappings)
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(self.localization.t("confirm_migration"))
        box.setText(self.localization.t("migration_preview"))
        box.setInformativeText("\n".join(lines))
        box.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if box.exec() != QMessageBox.StandardButton.Ok:
            return
        self._run_worker(analyze_only=False)

    def _run_worker(self, analyze_only: bool) -> None:
        if self.database_path is None:
            QMessageBox.warning(
                self,
                self.localization.t("no_database"),
                self.localization.t("select_database"),
            )
            return
        template = self.current_template()
        if not template.targets or not template.path_mappings:
            QMessageBox.warning(
                self,
                self.localization.t("error"),
                "Configure at least one target and one path mapping.",
            )
            return

        self.worker = MigrationWorker(
            self.database_path,
            template,
            analyze_only,
            self.logging_service,
        )
        self.worker.progress.connect(self._worker_progress)
        self.worker.result_ready.connect(self._analysis_ready)
        self.worker.finished_successfully.connect(self._worker_finished)
        self.worker.failed.connect(self._worker_failed)
        self.start_button.setEnabled(False)
        self.analyze_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.log_viewer.append_entry(
            "info",
            "Starting analysis" if analyze_only else "Starting migration",
        )
        self.worker.start()

    def stop_migration(self) -> None:
        if self.worker is not None:
            self.worker.cancel()

    def _worker_progress(self, level: str, message: str) -> None:
        self.log_viewer.append_entry(level, message)
        self.logging_service.info(message)

    def _analysis_ready(self, results: list[AnalysisResult]) -> None:
        total = sum(result.affected_rows for result in results)
        for result in results:
            old_path = result.old_path
            new_path = result.new_path
            table = result.table
            column = result.column
            affected = result.affected_rows
            self.log_viewer.append_entry(
                "info",
                f"{table}.{column}: {old_path} -> {new_path}: {affected} affected",
            )
        self.log_viewer.append_entry(
            "success",
            f"Analysis complete. Affected rows: {total}",
        )

    def _worker_finished(self, updated: int) -> None:
        self.start_button.setEnabled(True)
        self.analyze_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.database_browser.refresh()
        self.data_viewer.refresh()
        self.log_viewer.append_entry(
            "success",
            f"{self.localization.t('migration_complete')}: {updated} rows",
        )

    def _worker_failed(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.analyze_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.log_viewer.append_entry("error", message)
        QMessageBox.critical(
            self,
            self.localization.t("error"),
            f"{message}\n\nDetails were written to application.log.",
        )

    def _show_error(self, title: str, exc: BaseException) -> None:
        self.logging_service.error(title, exc)
        self.log_viewer.append_entry("error", f"{title}: {exc}")
        QMessageBox.critical(self, title, f"{title}: {exc}")
