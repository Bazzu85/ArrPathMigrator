from __future__ import annotations

import sqlite3

from database.sqlite_manager import SQLiteManager
from services.localization_service import LocalizationService
from ui.database_browser import DatabaseBrowser


def test_browser_starts_with_closed_database(qtbot) -> None:
    browser = DatabaseBrowser(LocalizationService())
    qtbot.addWidget(browser)

    browser.set_manager(SQLiteManager())

    assert browser.tree.topLevelItemCount() == 0


def test_browser_refreshes_after_database_open(qtbot, tmp_path) -> None:
    database_path = tmp_path / "browser.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Series (Path TEXT)")
    connection.close()

    manager = SQLiteManager()
    manager.open(database_path)
    browser = DatabaseBrowser(LocalizationService())
    qtbot.addWidget(browser)
    browser.set_manager(manager)

    assert browser.tree.topLevelItemCount() == 1
    manager.close()
