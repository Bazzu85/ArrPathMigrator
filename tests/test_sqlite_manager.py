from __future__ import annotations

import sqlite3
from pathlib import Path

from database.sqlite_manager import SQLiteManager


def test_replacement_updates_only_matching_rows(tmp_path: Path) -> None:
    database_path = tmp_path / "test.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Series (Id INTEGER PRIMARY KEY, Path TEXT)")
    connection.executemany(
        "INSERT INTO Series (Path) VALUES (?)",
        [
            ("H:\\Series\\Movie",),
            ("D:\\Anime\\Show",),
            ("/media/tv/Other",),
        ],
    )
    connection.commit()
    connection.close()

    manager = SQLiteManager()
    manager.open(database_path)
    assert manager.count_matches("Series", "Path", "H:\\Series") == 1
    assert manager.execute_replacement("Series", "Path", "H:\\Series", "/media/tv") == 1
    manager.connection.commit()
    rows = manager.connection.execute("SELECT Path FROM Series ORDER BY Id").fetchall()
    manager.close()
    assert rows[0][0] == "/media/tv/Movie"
    assert rows[2][0] == "/media/tv/Other"


def test_list_tables_and_columns(tmp_path: Path) -> None:
    database_path = tmp_path / "test.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Movies (Id INTEGER PRIMARY KEY, Path TEXT)")
    connection.commit()
    connection.close()

    manager = SQLiteManager(database_path)
    manager.open(database_path)
    tables = manager.list_tables()
    columns = manager.list_columns("Movies")
    manager.close()

    assert [item.name for item in tables] == ["Movies"]
    assert columns[1] == {"name": "Path", "type": "TEXT"}


def test_search_path_finds_matching_table_columns(tmp_path: Path) -> None:
    database_path = tmp_path / "test.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE Series (Id INTEGER PRIMARY KEY, Path TEXT)")
    connection.execute("CREATE TABLE Episodes (Id INTEGER PRIMARY KEY, RelativePath TEXT)")
    connection.execute(
        "INSERT INTO Series (Path) VALUES (?)",
        ("H:\\Series\\Show",),
    )
    connection.execute(
        "INSERT INTO Episodes (RelativePath) VALUES (?)",
        ("H:\\Series\\Show\\Episode.mkv",),
    )
    connection.execute(
        "INSERT INTO Episodes (RelativePath) VALUES (?)",
        ("H:\\Other\\Episode.mkv",),
    )
    connection.commit()
    connection.close()

    manager = SQLiteManager(database_path)
    manager.open(database_path)
    results = manager.search_path("H:\\Series")
    manager.close()

    assert [(item.table, item.column, item.affected_rows) for item in results] == [
        ("Episodes", "RelativePath", 1),
        ("Series", "Path", 1),
    ]
