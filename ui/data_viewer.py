from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from database.sqlite_manager import SQLiteManager
from services.localization_service import LocalizationService


class DataViewer(QWidget):
    def __init__(self, localization: LocalizationService) -> None:
        super().__init__()
        self.localization = localization
        self.manager: SQLiteManager | None = None
        self.table_name = ""
        self.offset = 0
        self.page_size = 500

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(localization.t("search"))
        search_button = QPushButton(localization.t("search"))
        search_button.clicked.connect(self.refresh)

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.search_edit)
        toolbar.addWidget(search_button)

        self.table = QTableView()
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.status_label = QLabel("")

        navigation = QHBoxLayout()
        previous = QPushButton("<")
        previous.clicked.connect(self.previous_page)
        next_button = QPushButton(">")
        next_button.clicked.connect(self.next_page)
        navigation.addWidget(previous)
        navigation.addWidget(self.status_label)
        navigation.addWidget(next_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(toolbar)
        layout.addWidget(self.table)
        layout.addLayout(navigation)

    def set_manager(self, manager: SQLiteManager | None) -> None:
        self.manager = manager
        self.table_name = ""
        self.table.setModel(QStandardItemModel())

    def show_table(self, table_name: str) -> None:
        self.table_name = table_name
        self.offset = 0
        self.refresh()

    def refresh(self) -> None:
        if self.manager is None or not self.table_name:
            return
        column_names, rows, total = self.manager.read_rows(
            self.table_name,
            search=self.search_edit.text(),
            limit=self.page_size,
            offset=self.offset,
        )
        model = QStandardItemModel(len(rows), len(column_names))
        model.setHorizontalHeaderLabels(column_names)
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                item = QStandardItem("" if value is None else str(value))
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                model.setItem(row_index, column_index, item)
        self.table.setModel(model)
        end = min(self.offset + len(rows), total)
        self.status_label.setText(f"{self.offset + 1}-{end} / {total}")

    def previous_page(self) -> None:
        self.offset = max(0, self.offset - self.page_size)
        self.refresh()

    def next_page(self) -> None:
        if self.offset + self.page_size < self.get_total():
            self.offset += self.page_size
            self.refresh()

    def get_total(self) -> int:
        if self.manager is None or not self.table_name:
            return 0
        _, _, total = self.manager.read_rows(
            self.table_name,
            search=self.search_edit.text(),
            limit=1,
            offset=0,
        )
        return total
