from __future__ import annotations

from pathlib import Path

from models.models import MigrationTarget, MigrationTemplate, PathMapping
from services.template_service import TemplateService


def test_template_round_trip(tmp_path: Path) -> None:
    service = TemplateService(tmp_path)
    template = MigrationTemplate(
        name="Test Template",
        targets=[MigrationTarget("Series", "Path")],
        path_mappings=[PathMapping("H:\\Series", "/media/tv")],
    )

    path = service.save(template)
    loaded = service.load(path)

    assert loaded.name == "Test Template"
    assert loaded.targets == [MigrationTarget("Series", "Path")]
    assert loaded.path_mappings == [PathMapping("H:\\Series", "/media/tv")]


def test_duplicate_template(tmp_path: Path) -> None:
    service = TemplateService(tmp_path)
    template = MigrationTemplate(name="Original")
    original = service.save(template)

    duplicate = service.duplicate(original)
    loaded = service.load(duplicate)

    assert loaded.name == "Original Copy"
