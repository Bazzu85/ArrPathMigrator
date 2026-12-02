from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
)

from models.models import AppConfig
from services.localization_service import LocalizationService


class SettingsDialog(QDialog):
    def __init__(
        self,
        localization: LocalizationService,
        config: AppConfig,
    ) -> None:
        super().__init__()
        self.setWindowTitle(localization.t("settings"))
        self.language = QComboBox()
        self.language.addItems(["it", "en"])
        self.language.setCurrentText(config.language)
        self.log_level = QComboBox()
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.log_level.setCurrentText(config.log_level)
        self.theme = QComboBox()
        self.theme.addItems(["dark"])
        form = QFormLayout(self)
        form.addRow(localization.t("language"), self.language)
        form.addRow(localization.t("log_level"), self.log_level)
        form.addRow(localization.t("theme"), self.theme)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def value(self) -> AppConfig:
        return AppConfig(
            language=self.language.currentText(),
            log_level=self.log_level.currentText(),
            theme=self.theme.currentText(),
        )
