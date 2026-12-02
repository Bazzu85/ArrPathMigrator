from __future__ import annotations

import json

from services.resource_service import ResourceService


class LocalizationService:
    def __init__(self, language: str = "it") -> None:
        self.language = language
        self.strings: dict[str, str] = {}
        self.load(language)

    def load(self, language: str) -> None:
        self.language = language if language in {"it", "en"} else "it"
        path = ResourceService.resource_path("resources", f"lang_{self.language}.json")
        if not path.exists():
            path = ResourceService.resource_path("resources", "lang_it.json")
        self.strings = json.loads(path.read_text(encoding="utf-8"))

    def t(self, key: str, fallback: str | None = None) -> str:
        return self.strings.get(key, fallback or key)
