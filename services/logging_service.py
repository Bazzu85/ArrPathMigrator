from __future__ import annotations

import logging
import traceback
from pathlib import Path


class LoggingService:
    def __init__(self, base_path: Path, level: str = "INFO") -> None:
        base_path.mkdir(parents=True, exist_ok=True)
        self.log_path = base_path / "application.log"
        self.logger = logging.getLogger("path_migrator")
        self.logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        self.logger.propagate = False
        self.logger.handlers.clear()

        handler = logging.FileHandler(self.log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self.logger.addHandler(handler)

    def info(self, message: str) -> None:
        self.logger.info(message)

    def warning(self, message: str) -> None:
        self.logger.warning(message)

    def error(self, message: str, exc: BaseException | None = None) -> None:
        if exc is None:
            self.logger.error(message)
        else:
            self.logger.error("%s\n%s", message, "".join(traceback.format_exception(exc)))
