CREATE TABLE IF NOT EXISTS policy_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_name TEXT NOT NULL,
    arm_name TEXT NOT NULL,
    count INTEGER NOT NULL,
    value REAL NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(policy_name, arm_name)
);
