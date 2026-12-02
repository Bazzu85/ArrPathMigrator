from __future__ import annotations

import json
from pathlib import Path

from models.models import MigrationTemplate


class TemplateService:
    def __init__(self, templates_path: Path) -> None:
        self.templates_path = templates_path
        self.templates_path.mkdir(parents=True, exist_ok=True)

    def list_templates(self) -> list[Path]:
        return sorted(self.templates_path.glob("*.json"))

    def load(self, path: Path) -> MigrationTemplate:
        data = json.loads(path.read_text(encoding="utf-8"))
        return MigrationTemplate.from_dict(data)

    def save(self, template: MigrationTemplate, path: Path | None = None) -> Path:
        safe_name = "".join(
            character if character.isalnum() or character in {" ", "-", "_"} else "_"
            for character in template.name
        ).strip()
        destination = path or self.templates_path / f"{safe_name or 'template'}.json"
        destination.write_text(
            json.dumps(template.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return destination

    def delete(self, path: Path) -> None:
        path.unlink(missing_ok=True)

    def duplicate(self, path: Path) -> Path:
        template = self.load(path)
        template.name = f"{template.name} Copy"
        return self.save(template)
