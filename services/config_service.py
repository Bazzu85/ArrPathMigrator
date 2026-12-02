from __future__ import annotations

import json
from pathlib import Path

from models.models import AppConfig


class ConfigService:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path

    def load(self) -> AppConfig:
        if not self.config_path.exists():
            self.save(AppConfig())
            return AppConfig()
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            return AppConfig(
                language=str(data.get("language", "it")),
                log_level=str(data.get("log_level", "INFO")),
                theme=str(data.get("theme", "dark")),
            )
        except (json.JSONDecodeError, OSError):
            config = AppConfig()
            self.save(config)
            return config

    def save(self, config: AppConfig) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "language": config.language,
            "log_level": config.log_level,
            "theme": config.theme,
        }
        self.config_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
