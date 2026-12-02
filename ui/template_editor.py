from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QPushButton,
    QWidget,
)

from services.localization_service import LocalizationService
from services.template_service import TemplateService


class TemplateEditor(QWidget):
    def __init__(
        self,
        localization: LocalizationService,
        template_service: TemplateService,
    ) -> None:
        super().__init__()
        self.localization = localization
        self.template_service = template_service
        self.current_path: Path | None = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.combo = QComboBox()
        self.refresh_templates()
        layout.addWidget(self.combo)

        actions = {
            "new": QPushButton(localization.t("new")),
            "load": QPushButton(localization.t("load")),
            "save": QPushButton(localization.t("save")),
            "rename": QPushButton(localization.t("rename")),
            "duplicate": QPushButton(localization.t("duplicate")),
            "delete": QPushButton(localization.t("delete")),
            "export": QPushButton(localization.t("export")),
            "import": QPushButton(localization.t("import")),
        }
        for button in actions.values():
            layout.addWidget(button)
        self.new_button = actions["new"]
        self.load_button = actions["load"]
        self.save_button = actions["save"]
        self.rename_button = actions["rename"]
        self.duplicate_button = actions["duplicate"]
        self.delete_button = actions["delete"]
        self.export_button = actions["export"]
        self.import_button = actions["import"]

    def refresh_templates(self) -> None:
        self.combo.clear()
        for path in self.template_service.list_templates():
            self.combo.addItem(path.stem, str(path))

    def get_selected_path(self) -> Path | None:
        data = self.combo.currentData()
        return Path(str(data)) if data else None
