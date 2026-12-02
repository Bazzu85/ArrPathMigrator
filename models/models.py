from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class MigrationTarget:
    table: str
    column: str


@dataclass(frozen=True, slots=True)
class PathMapping:
    old_path: str
    new_path: str


@dataclass(slots=True)
class MigrationTemplate:
    name: str
    targets: list[MigrationTarget] = field(default_factory=list)
    path_mappings: list[PathMapping] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "targets": [{"table": item.table, "column": item.column} for item in self.targets],
            "path_mappings": [
                {"old_path": item.old_path, "new_path": item.new_path}
                for item in self.path_mappings
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MigrationTemplate:
        if not isinstance(data.get("name"), str):
            raise ValueError("Template name must be a string")
        targets = []
        for item in data.get("targets", []):
            if not isinstance(item, dict) or not item.get("table") or not item.get("column"):
                raise ValueError("Invalid migration target")
            targets.append(MigrationTarget(str(item["table"]), str(item["column"])))
        mappings = []
        for item in data.get("path_mappings", []):
            if not isinstance(item, dict) or "old_path" not in item or "new_path" not in item:
                raise ValueError("Invalid path mapping")
            mappings.append(PathMapping(str(item["old_path"]), str(item["new_path"])))
        return cls(str(data["name"]), targets, mappings)


@dataclass(frozen=True, slots=True)
class TableInfo:
    name: str
    kind: str
    record_count: int


@dataclass(frozen=True, slots=True)
class AppConfig:
    language: str = "it"
    log_level: str = "INFO"
    theme: str = "dark"


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    table: str
    column: str
    old_path: str
    new_path: str
    affected_rows: int


@dataclass(frozen=True, slots=True)
class PathUsage:
    table: str
    column: str
    affected_rows: int
