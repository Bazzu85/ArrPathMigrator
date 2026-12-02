from __future__ import annotations

import sqlite3

from PySide6.QtWidgets import QDialog, QPushButton, QTableWidget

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


def test_column_is_added_only_on_button_or_double_click(qtbot, tmp_path) -> None:
    database_path = tmp_path / "browser.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Series (Path TEXT)")
    connection.close()

    manager = SQLiteManager()
    manager.open(database_path)
    browser = DatabaseBrowser(LocalizationService())
    qtbot.addWidget(browser)
    browser.set_manager(manager)
    emitted = []
    browser.column_selected.connect(lambda table, column: emitted.append((table, column)))
    column_item = browser.tree.topLevelItem(0).child(0)

    browser.tree.setCurrentItem(column_item)
    assert emitted == []
    assert browser.add_target_button.isEnabled()

    browser.add_target_button.click()
    assert emitted == [("Series", "Path")]

    emitted.clear()
    browser.tree.itemDoubleClicked.emit(column_item, 0)
    assert emitted == [("Series", "Path")]
    manager.close()


def test_search_results_can_be_added_by_button_or_double_click(
    qtbot, tmp_path, monkeypatch
) -> None:
    database_path = tmp_path / "browser.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Series (Path TEXT)")
    connection.execute("INSERT INTO Series VALUES ('/media/tv/Show')")
    connection.commit()
    connection.close()

    manager = SQLiteManager()
    manager.open(database_path)
    browser = DatabaseBrowser(LocalizationService())
    qtbot.addWidget(browser)
    browser.set_manager(manager)
    browser.search_path_edit.setText("/media/tv")
    emitted = []
    browser.column_selected.connect(lambda table, column: emitted.append((table, column)))
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: 0)

    browser.search_path()
    result_table = browser.findChildren(QTableWidget)[-1]
    result_table.setCurrentCell(0, 0)
    result_table.cellDoubleClicked.emit(0, 0)
    assert emitted == [("Series", "Path")]

    browser.search_path()
    dialog = browser.findChildren(QDialog)[-1]
    result_table = dialog.findChild(QTableWidget)
    add_button = next(
        button
        for button in dialog.findChildren(QPushButton)
        if button.text() == browser.localization.t("add_selected_column")
    )
    result_table.setCurrentCell(0, 0)
    result_table.cellClicked.emit(0, 0)
    assert add_button.isEnabled()
    add_button.click()
    assert emitted == [("Series", "Path"), ("Series", "Path")]
    manager.close()
