from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    stage TEXT NOT NULL DEFAULT 'problem',
    audience TEXT NOT NULL DEFAULT '',
    pain TEXT NOT NULL DEFAULT '',
    price_hypothesis TEXT NOT NULL DEFAULT '',
    primary_channel TEXT NOT NULL DEFAULT '',
    next_marketing_action TEXT NOT NULL DEFAULT '',
    next_build_action TEXT NOT NULL DEFAULT '',
    build_budget INTEGER,
    build_spent INTEGER NOT NULL DEFAULT 0,
    visibility TEXT NOT NULL DEFAULT 'private',
    last_exposure_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS exposures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    channel TEXT NOT NULL,
    audience TEXT NOT NULL DEFAULT '',
    reference TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    count INTEGER NOT NULL DEFAULT 1,
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    weight TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    value TEXT NOT NULL DEFAULT '',
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    decision_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    decided_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS playbooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    channel_tags TEXT NOT NULL DEFAULT '[]',
    audience_tags TEXT NOT NULL DEFAULT '[]',
    steps TEXT NOT NULL DEFAULT '[]',
    is_default INTEGER NOT NULL DEFAULT 1
);
"""


DEFAULT_PLAYBOOKS = [
    {
        "name": "Cold DM Validation",
        "channel_tags": ["direct-outreach", "linkedin", "x"],
        "audience_tags": ["founders", "operators"],
        "steps": [
            "Write one pain-specific DM.",
            "Send to 20 exact-fit people.",
            "Ask for a reply, not a call.",
            "Log replies as signals.",
        ],
    },
    {
        "name": "Free Utility SEO",
        "channel_tags": ["seo", "lead-magnet"],
        "audience_tags": ["searchers", "builders"],
        "steps": [
            "Ship one tiny public utility.",
            "Target one narrow query.",
            "Add a clear CTA to the paid or waitlist offer.",
            "Track visits, signups, and repeated asks.",
        ],
    },
    {
        "name": "Build-in-Public Launch",
        "channel_tags": ["build-in-public", "x", "indie-hackers"],
        "audience_tags": ["indie-hackers", "solo-founders"],
        "steps": [
            "Post the problem and price hypothesis.",
            "Share one demo artifact.",
            "Ask for testers with the pain today.",
            "Record public replies separately from likes.",
        ],
    },
]


class Database:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def bootstrap(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            self._seed_playbooks(conn)

    def _seed_playbooks(self, conn: sqlite3.Connection) -> None:
        for playbook in DEFAULT_PLAYBOOKS:
            conn.execute(
                """
                INSERT OR IGNORE INTO playbooks
                    (name, channel_tags, audience_tags, steps, is_default)
                VALUES (?, ?, ?, ?, 1)
                """,
                (
                    playbook["name"],
                    json.dumps(playbook["channel_tags"]),
                    json.dumps(playbook["audience_tags"]),
                    json.dumps(playbook["steps"]),
                ),
            )


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)
