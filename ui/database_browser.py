from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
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
    column_selected = Signal(str, str)

    def __init__(self, localization: LocalizationService) -> None:
        super().__init__()
        self.localization = localization
        self.manager: SQLiteManager | None = None
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([localization.t("tables"), localization.t("records")])
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        search_layout = QHBoxLayout()
        self.search_path_edit = QLineEdit()
        self.search_path_edit.setPlaceholderText(localization.t("search_path"))
        self.search_path_edit.returnPressed.connect(self.search_path)
        self.search_path_button = QPushButton(localization.t("search"))
        self.search_path_button.clicked.connect(self.search_path)
        search_layout.addWidget(self.search_path_edit)
        search_layout.addWidget(self.search_path_button)
        layout.addLayout(search_layout)
        layout.addWidget(self.tree)
        self.add_target_button = QPushButton(localization.t("add_selected_column"))
        self.add_target_button.setEnabled(False)
        layout.addWidget(self.add_target_button)
        self.tree.itemSelectionChanged.connect(self._on_selection)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.add_target_button.clicked.connect(self._on_add_target_clicked)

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
                    child.setData(0, 31, table.name)
                    child.setData(0, 32, column["name"])
                    item.addChild(child)

    def _on_selection(self) -> None:
        item = self.tree.currentItem()
        if item is None:
            return
        table = item.data(0, 32)
        if isinstance(table, TableInfo):
            self.table_selected.emit(table.name)
            self.add_target_button.setEnabled(False)
            return
        table_name = item.data(0, 31)
        column_name = item.data(0, 32)
        if isinstance(table_name, str) and isinstance(column_name, str):
            self.add_target_button.setEnabled(True)
        else:
            self.add_target_button.setEnabled(False)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        self._add_selected_column(item)

    def _on_add_target_clicked(self, _checked: bool = False) -> None:
        self._add_selected_column()

    def _add_selected_column(self, item: QTreeWidgetItem | None = None) -> None:
        if item is None:
            item = self.tree.currentItem()
        if item is None:
            return
        table_name = item.data(0, 31)
        column_name = item.data(0, 32)
        if isinstance(table_name, str) and isinstance(column_name, str):
            self.column_selected.emit(table_name, column_name)

    def search_path(self) -> None:
        path = self.search_path_edit.text().strip()
        if not path or self.manager is None:
            return
        results = self.manager.search_path(path)
        dialog = QDialog(self)
        dialog.setWindowTitle(self.localization.t("path_search_results"))
        dialog.resize(600, 400)
        layout = QVBoxLayout(dialog)
        layout.addWidget(
            QLabel(
                self.localization.t("search_path_summary").format(
                    path=path,
                    count=len(results),
                )
            )
        )
        table = QTableWidget(len(results), 3)
        table.setHorizontalHeaderLabels(
            [
                self.localization.t("table"),
                self.localization.t("column"),
                self.localization.t("affected_records"),
            ]
        )
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        for row, usage in enumerate(results):
            table.setItem(row, 0, QTableWidgetItem(usage.table))
            table.setItem(row, 1, QTableWidgetItem(usage.column))
            table.setItem(row, 2, QTableWidgetItem(str(usage.affected_rows)))
        table.resizeColumnsToContents()
        add_button = QPushButton(self.localization.t("add_selected_column"))
        add_button.setEnabled(False)
        selected_row = [-1]

        def select_result(row: int, _column: int) -> None:
            selected_row[0] = row
            add_button.setEnabled(True)

        table.cellClicked.connect(select_result)
        add_button.clicked.connect(
            lambda _checked=False: self._add_search_result(table, selected_row[0])
        )
        table.cellDoubleClicked.connect(lambda row, _column: self._add_search_result(table, row))
        layout.addWidget(table)
        layout.addWidget(add_button)
        close_button = QPushButton(self.localization.t("close"))
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        dialog.exec()

    def _add_search_result(self, table: QTableWidget, row: int | None = None) -> None:
        if row is None:
            row = table.currentRow()
        if row < 0:
            return
        table_item = table.item(row, 0)
        column_item = table.item(row, 1)
        if table_item is not None and column_item is not None:
            self.column_selected.emit(table_item.text(), column_item.text())
