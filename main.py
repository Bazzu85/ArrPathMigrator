from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from services.localization_service import LocalizationService
from ui.main_window import MainWindow


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("PathMigrator")
    localization = LocalizationService()
    window = MainWindow(localization)
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
