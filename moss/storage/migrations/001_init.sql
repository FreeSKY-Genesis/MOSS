CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    turn_id INTEGER NOT NULL,
    user_text TEXT,
    reply_text TEXT,
    intent_type TEXT,
    decision_type TEXT,
    style_arm TEXT,
    reward_total REAL,
    latency_ms INTEGER,
    created_at TEXT NOT NULL,
    UNIQUE(session_id, turn_id)
);
