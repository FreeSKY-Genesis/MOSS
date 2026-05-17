from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from moss.logging.log_writer import JsonlLogWriter
from moss.logging.schemas import ToolLogEvent, TurnLogEvent
from moss.utils.config import resolve_project_path


class EventLogger:
    def __init__(self, project_root: Path, config: Dict[str, Any]):
        logging_cfg = config.get("logging", {}).get("logging", {})
        self.enabled = bool(logging_cfg.get("enabled", False))
        self.schema_version = str(logging_cfg.get("schema_version", "1.0"))

        redact_text = bool(logging_cfg.get("redact_text", True))
        max_text_chars = int(logging_cfg.get("max_text_chars", 500))

        turn_path = resolve_project_path(
            project_root,
            logging_cfg.get("turn_log_path", "data/logs/events/turns.jsonl"),
        )
        tool_path = resolve_project_path(
            project_root,
            logging_cfg.get("tool_log_path", "data/logs/events/tools.jsonl"),
        )

        self.turn_writer = JsonlLogWriter(
            turn_path,
            redact_text=redact_text,
            max_text_chars=max_text_chars,
        )
        self.tool_writer = JsonlLogWriter(
            tool_path,
            redact_text=redact_text,
            max_text_chars=max_text_chars,
        )

    def log_turn(self, event: TurnLogEvent) -> None:
        if not self.enabled:
            return

        self._safe_write(self.turn_writer, event.to_dict())

    def log_tool(self, event: ToolLogEvent) -> None:
        if not self.enabled:
            return

        self._safe_write(self.tool_writer, event.to_dict())

    @staticmethod
    def _safe_write(writer: JsonlLogWriter, event: Dict[str, Any]) -> None:
        try:
            writer.write(event)
        except Exception as exc:
            print(f"[Logger] 写日志失败：{type(exc).__name__}: {exc}")
