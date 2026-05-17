import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.storage import SQLiteStore
from moss.utils.config import load_project_config, resolve_project_path


def main():
    config = load_project_config(ROOT / "configs")
    db_path = resolve_project_path(
        ROOT,
        config["dev"].get("paths", {}).get("sqlite_db", "data/db/moss.sqlite3"),
    )
    migration_dir = ROOT / "moss" / "storage" / "migrations"

    store = SQLiteStore(db_path)
    applied = store.apply_migrations(migration_dir.glob("*.sql"))

    print(f"SQLite 数据库已准备：{db_path}")
    if applied:
        print(f"本次执行迁移：{', '.join(applied)}")
    else:
        print("没有新的迁移需要执行。")


if __name__ == "__main__":
    main()
