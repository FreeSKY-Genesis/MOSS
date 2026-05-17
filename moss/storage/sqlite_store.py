from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable


class SQLiteStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def apply_migrations(self, migration_paths: Iterable[Path]) -> list[str]:
        applied: list[str] = []

        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            existing = {
                row["version"]
                for row in conn.execute("SELECT version FROM schema_migrations")
            }

            for path in sorted(Path(p) for p in migration_paths):
                version = path.name
                if version in existing:
                    continue

                sql = path.read_text(encoding="utf-8").strip()
                if not sql:
                    raise ValueError(f"迁移文件为空: {path}")

                conn.executescript(sql)
                conn.execute(
                    "INSERT INTO schema_migrations(version) VALUES (?)",
                    (version,),
                )
                applied.append(version)

        return applied

    def table_names(self) -> list[str]:
        with self.connect() as conn:
            return [
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                )
            ]
