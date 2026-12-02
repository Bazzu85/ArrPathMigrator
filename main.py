from __future__ import annotations

import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from services.localization_service import LocalizationService
from services.resource_service import ResourceService
from ui.main_window import MainWindow


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("PathMigrator")
    application.setWindowIcon(
        QIcon(str(ResourceService.resource_path("resources", "pathmigrator.png")))
    )
    localization = LocalizationService()
    window = MainWindow(localization)
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
