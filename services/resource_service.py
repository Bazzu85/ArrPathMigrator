from __future__ import annotations

import sys
from pathlib import Path


class ResourceService:
    @staticmethod
    def base_path() -> Path:
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            return Path(sys._MEIPASS)
        return Path(__file__).resolve().parent.parent

    @classmethod
    def resource_path(cls, *parts: str) -> Path:
        return cls.base_path().joinpath(*parts)

    @classmethod
    def writable_base_path(cls) -> Path:
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve().parent
        return cls.base_path()
