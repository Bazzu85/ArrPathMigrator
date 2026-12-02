from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from models.models import PathUsage, TableInfo


class SQLiteManager:
    def __init__(self, database_path: Path | None = None) -> None:
        self.database_path = database_path
        self.connection: sqlite3.Connection | None = None

    def open(self, database_path: Path) -> None:
        self.close()
        connection = sqlite3.connect(str(database_path), timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = OFF")
        self.database_path = database_path
        self.connection = connection

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
        self.connection = None

    def _require_connection(self) -> sqlite3.Connection:
        if self.connection is None:
            raise sqlite3.OperationalError("No SQLite database is open")
        return self.connection

    def list_tables(self) -> list[TableInfo]:
        connection = self._require_connection()
        rows = connection.execute(
            "SELECT name, type FROM sqlite_master "
            "WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' "
            "ORDER BY type, name"
        ).fetchall()
        result = []
        for row in rows:
            count_row = connection.execute(
                f"SELECT COUNT(*) AS count FROM {self.quote_identifier(str(row['name']))}"
            ).fetchone()
            result.append(TableInfo(str(row["name"]), str(row["type"]), int(count_row["count"])))
        return result

    def list_columns(self, table_name: str) -> list[dict[str, str]]:
        connection = self._require_connection()
        rows = connection.execute(
            f"PRAGMA table_info({self.quote_identifier(table_name)})"
        ).fetchall()
        return [{"name": str(row["name"]), "type": str(row["type"] or "ANY")} for row in rows]

    def read_rows(
        self,
        table_name: str,
        search: str = "",
        order_column: str | None = None,
        descending: bool = False,
        limit: int = 500,
        offset: int = 0,
    ) -> tuple[list[str], list[list[Any]], int]:
        connection = self._require_connection()
        columns = self.list_columns(table_name)
        column_names = [item["name"] for item in columns]
        table = self.quote_identifier(table_name)
        parameters: list[Any] = []

        where = ""
        if search:
            conditions = [
                f"CAST({self.quote_identifier(name)} AS TEXT) LIKE ?" for name in column_names
            ]
            where = " WHERE " + " OR ".join(conditions)
            parameters.extend([f"%{search}%"] * len(column_names))

        count_row = connection.execute(
            f"SELECT COUNT(*) AS count FROM {table}{where}",
            parameters,
        ).fetchone()
        total = int(count_row["count"])

        order = ""
        if order_column in column_names:
            order = f" ORDER BY {self.quote_identifier(order_column)}"
            if descending:
                order += " DESC"
        query = f"SELECT * FROM {table}{where}{order} LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])
        rows = connection.execute(query, parameters).fetchall()
        return column_names, [list(row) for row in rows], total

    def count_matches(self, table: str, column: str, old_path: str) -> int:
        connection = self._require_connection()
        table_id = self.quote_identifier(table)
        column_id = self.quote_identifier(column)
        row = connection.execute(
            f"SELECT COUNT(*) AS count FROM {table_id} "
            f"WHERE {column_id} IS NOT NULL AND CAST({column_id} AS TEXT) LIKE ?",
            (f"%{old_path}%",),
        ).fetchone()
        return int(row["count"])

    def search_path(self, path: str) -> list[PathUsage]:
        connection = self._require_connection()
        results: list[PathUsage] = []
        for table in self.list_tables():
            if table.kind != "table":
                continue
            for column in self.list_columns(table.name):
                table_id = self.quote_identifier(table.name)
                column_id = self.quote_identifier(column["name"])
                row = connection.execute(
                    f"SELECT COUNT(*) AS count FROM {table_id} "
                    f"WHERE {column_id} IS NOT NULL "
                    f"AND CAST({column_id} AS TEXT) LIKE ?",
                    (f"%{path}%",),
                ).fetchone()
                affected_rows = int(row["count"])
                if affected_rows > 0:
                    results.append(PathUsage(table.name, column["name"], affected_rows))
        return results

    def execute_replacement(
        self,
        table: str,
        column: str,
        old_path: str,
        new_path: str,
    ) -> int:
        connection = self._require_connection()
        table_id = self.quote_identifier(table)
        column_id = self.quote_identifier(column)
        cursor = connection.execute(
            f"UPDATE {table_id} "
            f"SET {column_id} = CASE "
            f"WHEN ? LIKE '/%' THEN "
            f"REPLACE(REPLACE({column_id}, ?, ?), ?, ?) "
            f"ELSE REPLACE({column_id}, ?, ?) END "
            f"WHERE {column_id} IS NOT NULL "
            f"AND CAST({column_id} AS TEXT) LIKE ?",
            (
                new_path,
                old_path,
                new_path,
                "\\",
                "/",
                old_path,
                new_path,
                f"%{old_path}%",
            ),
        )
        return int(cursor.rowcount)

    def transaction_iterator(self) -> Iterator[None]:
        connection = self._require_connection()
        connection.execute("BEGIN")
        yield
        connection.commit()

    @staticmethod
    def quote_identifier(identifier: str) -> str:
        return '"' + identifier.replace('"', '""') + '"'
