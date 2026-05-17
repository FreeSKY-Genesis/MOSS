from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from moss.agent.tools.base import Tool
from moss.utils.ids import new_id
from moss.utils.jsonx import append_jsonl


class ReminderTool(Tool):
    name = "reminder"
    description = "保存本地提醒草稿；当前版本不做系统级定时通知。"
    has_side_effects = True

    def __init__(self, reminders_path: Path):
        self.reminders_path = Path(reminders_path)

    def run(self, **kwargs) -> Dict[str, Any]:
        text = str(kwargs.get("text", "")).strip()

        if not text:
            raise ValueError("提醒内容不能为空")

        reminder = {
            "id": new_id(),
            "text": text,
            "status": "draft",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        append_jsonl(reminder, self.reminders_path)

        return {
            "reminder_id": reminder["id"],
            "status": "draft",
            "message": "提醒已保存为草稿，当前版本还不会主动定时通知。",
            "path": str(self.reminders_path),
        }
