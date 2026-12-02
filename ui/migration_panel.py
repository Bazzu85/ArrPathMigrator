from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.models import MigrationTarget, PathMapping
from services.localization_service import LocalizationService


class TargetDialog(QDialog):
    def __init__(
        self,
        localization: LocalizationService,
        target: MigrationTarget | None = None,
    ) -> None:
        super().__init__()
        self.setWindowTitle(localization.t("add_target"))
        self.table_edit = QLineEdit(target.table if target else "")
        self.column_edit = QLineEdit(target.column if target else "")
        form = QFormLayout(self)
        form.addRow(localization.t("table"), self.table_edit)
        form.addRow(localization.t("column"), self.column_edit)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def value(self) -> MigrationTarget:
        return MigrationTarget(self.table_edit.text().strip(), self.column_edit.text().strip())


class MappingDialog(QDialog):
    def __init__(
        self,
        localization: LocalizationService,
        mapping: PathMapping | None = None,
    ) -> None:
        super().__init__()
        self.setWindowTitle(localization.t("add_mapping"))
        self.old_edit = QLineEdit(mapping.old_path if mapping else "")
        self.new_edit = QLineEdit(mapping.new_path if mapping else "")
        form = QFormLayout(self)
        form.addRow(localization.t("old_path"), self.old_edit)
        form.addRow(localization.t("new_path"), self.new_edit)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def value(self) -> PathMapping:
        return PathMapping(self.old_edit.text(), self.new_edit.text())


class MigrationPanel(QWidget):
    def __init__(self, localization: LocalizationService) -> None:
        super().__init__()
        self.localization = localization
        self.targets: list[MigrationTarget] = []
        self.mappings: list[PathMapping] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        layout.addWidget(QLabel(localization.t("table")))
        self.target_list = QListWidget()
        self.target_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.target_list)
        target_buttons = QHBoxLayout()
        self.target_add = QPushButton(localization.t("add_target"))
        self.target_edit = QPushButton(localization.t("edit_target"))
        self.target_remove = QPushButton(localization.t("remove_target"))
        self.target_duplicate = QPushButton(localization.t("duplicate_target"))
        for button in (
            self.target_add,
            self.target_edit,
            self.target_remove,
            self.target_duplicate,
        ):
            target_buttons.addWidget(button)
        layout.addLayout(target_buttons)

        layout.addWidget(QLabel(localization.t("old_path")))
        self.mapping_list = QListWidget()
        self.mapping_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.mapping_list)
        mapping_buttons = QHBoxLayout()
        self.mapping_add = QPushButton(localization.t("add_mapping"))
        self.mapping_edit = QPushButton(localization.t("edit_mapping"))
        self.mapping_remove = QPushButton(localization.t("remove_mapping"))
        self.mapping_duplicate = QPushButton(localization.t("duplicate_mapping"))
        for button in (
            self.mapping_add,
            self.mapping_edit,
            self.mapping_remove,
            self.mapping_duplicate,
        ):
            mapping_buttons.addWidget(button)
        layout.addLayout(mapping_buttons)

        self.target_add.clicked.connect(self.add_target)
        self.target_edit.clicked.connect(self.edit_target)
        self.target_remove.clicked.connect(self.remove_targets)
        self.target_duplicate.clicked.connect(self.duplicate_targets)
        self.mapping_add.clicked.connect(self.add_mapping)
        self.mapping_edit.clicked.connect(self.edit_mapping)
        self.mapping_remove.clicked.connect(self.remove_mappings)
        self.mapping_duplicate.clicked.connect(self.duplicate_mappings)

    def refresh_targets(self) -> None:
        self.target_list.clear()
        for target in self.targets:
            item = QListWidgetItem(f"{target.table}.{target.column}")
            item.setData(32, target)
            self.target_list.addItem(item)

    def refresh_mappings(self) -> None:
        self.mapping_list.clear()
        for mapping in self.mappings:
            item = QListWidgetItem(f"{mapping.old_path} -> {mapping.new_path}")
            item.setData(32, mapping)
            self.mapping_list.addItem(item)

    def add_target(self) -> None:
        dialog = TargetDialog(self.localization)
        if dialog.exec():
            value = dialog.value()
            if value.table and value.column:
                self.targets.append(value)
                self.refresh_targets()

    def add_target_value(self, table: str, column: str) -> None:
        value = MigrationTarget(table, column)
        if value not in self.targets:
            self.targets.append(value)
            self.refresh_targets()

    def edit_target(self) -> None:
        item = self.target_list.currentItem()
        if item is None:
            return
        target = item.data(32)
        if not isinstance(target, MigrationTarget):
            return
        dialog = TargetDialog(self.localization, target)
        if dialog.exec():
            index = self.target_list.row(item)
            self.targets[index] = dialog.value()
            self.refresh_targets()

    def remove_targets(self) -> None:
        selected = set(self.target_list.selectedIndexes())
        if not selected:
            return
        rows = sorted((index.row() for index in selected), reverse=True)
        for row in rows:
            del self.targets[row]
        self.refresh_targets()

    def duplicate_targets(self) -> None:
        selected = [item.data(32) for item in self.target_list.selectedItems()]
        for item in selected:
            if isinstance(item, MigrationTarget):
                self.targets.append(item)
        self.refresh_targets()

    def add_mapping(self) -> None:
        dialog = MappingDialog(self.localization)
        if dialog.exec():
            value = dialog.value()
            if value.old_path:
                self.mappings.append(value)
                self.refresh_mappings()

    def edit_mapping(self) -> None:
        item = self.mapping_list.currentItem()
        if item is None:
            return
        mapping = item.data(32)
        if not isinstance(mapping, PathMapping):
            return
        dialog = MappingDialog(self.localization, mapping)
        if dialog.exec():
            index = self.mapping_list.row(item)
            self.mappings[index] = dialog.value()
            self.refresh_mappings()

    def remove_mappings(self) -> None:
        selected = set(self.mapping_list.selectedIndexes())
        rows = sorted((index.row() for index in selected), reverse=True)
        for row in rows:
            del self.mappings[row]
        self.refresh_mappings()

    def duplicate_mappings(self) -> None:
        selected = [item.data(32) for item in self.mapping_list.selectedItems()]
        for item in selected:
            if isinstance(item, PathMapping):
                self.mappings.append(item)
        self.refresh_mappings()
