from __future__ import annotations

from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import QPlainTextEdit


class LogViewer(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setMaximumBlockCount(5000)

    def append_entry(self, level: str, message: str) -> None:
        colors = {
            "debug": QColor("#8a8a8a"),
            "info": QColor("#e6e6e6"),
            "warning": QColor("#ffd166"),
            "error": QColor("#ff6b6b"),
            "success": QColor("#69db7c"),
        }
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.setTextCursor(cursor)
        cursor.insertText(f"[{level.upper()}] {message}\n")
        block_format = QTextCharFormat()
        block_format.setForeground(colors.get(level.lower(), QColor("#ffffff")))
        cursor.select(cursor.SelectionType.BlockUnderCursor)
        cursor.setCharFormat(block_format)
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())
