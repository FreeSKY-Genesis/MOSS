from moss.storage import SQLiteStore


def test_sqlite_store_applies_migrations_once(tmp_path):
    migration_dir = tmp_path / "migrations"
    migration_dir.mkdir()
    (migration_dir / "001_init.sql").write_text(
        "CREATE TABLE IF NOT EXISTS demo(id INTEGER PRIMARY KEY);",
        encoding="utf-8",
    )

    store = SQLiteStore(tmp_path / "moss.sqlite3")

    assert store.apply_migrations(migration_dir.glob("*.sql")) == ["001_init.sql"]
    assert store.apply_migrations(migration_dir.glob("*.sql")) == []
    assert "demo" in store.table_names()
    assert "schema_migrations" in store.table_names()
