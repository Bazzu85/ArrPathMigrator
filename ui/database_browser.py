from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.sqlite_manager import SQLiteManager
from models.models import TableInfo
from services.localization_service import LocalizationService


class DatabaseBrowser(QWidget):
    table_selected = Signal(str)

    def __init__(self, localization: LocalizationService) -> None:
        super().__init__()
        self.localization = localization
        self.manager: SQLiteManager | None = None
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([localization.t("tables"), localization.t("records")])
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.tree)
        self.tree.itemSelectionChanged.connect(self._on_selection)

    def set_manager(self, manager: SQLiteManager | None) -> None:
        self.manager = manager
        self.refresh()

    def refresh(self) -> None:
        self.tree.clear()
        if self.manager is None or self.manager.connection is None:
            return
        for table in self.manager.list_tables():
            item = QTreeWidgetItem([f"{table.name} ({table.kind})", str(table.record_count)])
            item.setData(0, 32, table)
            self.tree.addTopLevelItem(item)
            if table.kind == "table":
                for column in self.manager.list_columns(table.name):
                    child = QTreeWidgetItem([f"  {column['name']}", column["type"]])
                    item.addChild(child)

    def _on_selection(self) -> None:
        item = self.tree.currentItem()
        if item is None:
            return
        table = item.data(0, 32)
        if isinstance(table, TableInfo):
            self.table_selected.emit(table.name)
