from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from moss.agent.tools.base import Tool
from moss.utils.ids import new_id
from moss.utils.jsonx import append_jsonl


class NoteTool(Tool):
    name = "note"
    description = "把用户明确要求记录的内容保存到本地 JSONL 笔记。"
    has_side_effects = True

    def __init__(self, notes_path: Path):
        self.notes_path = Path(notes_path)

    def run(self, **kwargs) -> Dict[str, Any]:
        content = str(kwargs.get("content", "")).strip()

        if not content:
            raise ValueError("笔记内容不能为空")

        note = {
            "id": new_id(),
            "content": content,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        append_jsonl(note, self.notes_path)

        return {
            "note_id": note["id"],
            "content": content,
            "path": str(self.notes_path),
        }
