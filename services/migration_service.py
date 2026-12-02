from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from database.sqlite_manager import SQLiteManager
from models.models import AnalysisResult, MigrationTemplate
from services.logging_service import LoggingService


class MigrationWorker(QThread):
    progress = Signal(str, str)
    result_ready = Signal(list)
    finished_successfully = Signal(int)
    failed = Signal(str)

    def __init__(
        self,
        database_path: Path,
        template: MigrationTemplate,
        analyze_only: bool,
        logger: LoggingService,
    ) -> None:
        super().__init__()
        self.database_path = database_path
        self.template = template
        self.analyze_only = analyze_only
        self.logger = logger
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True
        self.progress.emit("warning", "Cancellation requested")

    def run(self) -> None:
        manager = SQLiteManager()
        try:
            manager.open(self.database_path)
            backup_path: Path | None = None
            if not self.analyze_only:
                backup_path = self.create_backup()
                self.progress.emit("info", f"Backup created: {backup_path}")

            results: list[AnalysisResult] = []
            total_updated = 0
            manager.connection.execute("BEGIN")
            for target in self.template.targets:
                if self._cancelled:
                    manager.connection.rollback()
                    self.progress.emit("warning", "Migration cancelled")
                    return
                for mapping in self.template.path_mappings:
                    if self._cancelled:
                        manager.connection.rollback()
                        return
                    affected = manager.count_matches(target.table, target.column, mapping.old_path)
                    results.append(
                        AnalysisResult(
                            target.table,
                            target.column,
                            mapping.old_path,
                            mapping.new_path,
                            affected,
                        )
                    )
                    self.progress.emit(
                        "info",
                        f"{target.table}.{target.column}: {affected} affected",
                    )
                    if affected > 0 and not self.analyze_only:
                        updated = manager.execute_replacement(
                            target.table,
                            target.column,
                            mapping.old_path,
                            mapping.new_path,
                        )
                        total_updated += updated
                        self.progress.emit(
                            "success",
                            f"Updated {updated} rows in {target.table}.{target.column}",
                        )
            if not self.analyze_only:
                manager.connection.commit()
            manager.close()
            self.result_ready.emit(results)
            self.finished_successfully.emit(total_updated)
        except Exception as exc:
            if manager.connection is not None:
                try:
                    manager.connection.rollback()
                except Exception:
                    pass
            self.logger.error("Migration operation failed", exc)
            self.failed.emit(str(exc))
        finally:
            manager.close()

    def create_backup(self) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.database_path.with_name(f"{self.database_path.name}.backup_{timestamp}")
        shutil.copy2(self.database_path, backup_path)
        self.logger.info(f"Created backup: {backup_path}")
        return backup_path
