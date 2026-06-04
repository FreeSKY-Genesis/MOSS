from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from moss.agent.tools.base import Tool
from moss.utils.ids import new_id
from moss.utils.jsonx import append_jsonl


class NoteTool(Tool):
    name: str = "note"
    description: str = "把用户明确要求记录的内容保存到本地 JSONL 笔记。"
    json_args_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "需要写入本地笔记的正文，不包含“记一下”等触发词。",
            }
        },
        "required": ["content"],
    }
    has_side_effects: bool = True
    requires_confirmation: bool = True

    def __init__(self, notes_path: Path):
        super().__init__(notes_path=Path(notes_path))

    def _execute(self, **kwargs) -> Dict[str, Any]:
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
