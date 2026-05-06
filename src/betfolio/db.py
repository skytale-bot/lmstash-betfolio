from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS password_credentials (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS web_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_hash TEXT NOT NULL UNIQUE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TEXT
);

CREATE TABLE IF NOT EXISTS oauth_clients (
    client_id TEXT PRIMARY KEY,
    client_name TEXT NOT NULL DEFAULT '',
    redirect_uris TEXT NOT NULL DEFAULT '[]',
    scope TEXT NOT NULL DEFAULT '',
    token_endpoint_auth_method TEXT NOT NULL DEFAULT 'none',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS oauth_authorization_codes (
    code_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id TEXT NOT NULL REFERENCES oauth_clients(client_id) ON DELETE CASCADE,
    redirect_uri TEXT NOT NULL,
    scope TEXT NOT NULL,
    resource TEXT NOT NULL,
    code_challenge TEXT NOT NULL,
    code_challenge_method TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    consumed_at TEXT
);

CREATE TABLE IF NOT EXISTS oauth_token_grants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id TEXT NOT NULL REFERENCES oauth_clients(client_id) ON DELETE CASCADE,
    access_jti TEXT NOT NULL UNIQUE,
    refresh_token_hash TEXT NOT NULL UNIQUE,
    scope TEXT NOT NULL,
    resource TEXT NOT NULL,
    access_expires_at TEXT NOT NULL,
    refresh_expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TEXT
);

CREATE TABLE IF NOT EXISTS oauth_token_revocations (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    client_id TEXT,
    revoked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    channel TEXT NOT NULL,
    audience TEXT NOT NULL DEFAULT '',
    reference TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    count INTEGER NOT NULL DEFAULT 1,
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    kind TEXT NOT NULL,
    weight TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    value TEXT NOT NULL DEFAULT '',
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    decision_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    decided_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hypotheses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    audience TEXT NOT NULL DEFAULT '',
    pain TEXT NOT NULL DEFAULT '',
    price_hypothesis TEXT NOT NULL DEFAULT '',
    primary_channel TEXT NOT NULL DEFAULT '',
    next_marketing_action TEXT NOT NULL DEFAULT '',
    next_build_action TEXT NOT NULL DEFAULT '',
    pivot_reason TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    archived_at TEXT,
    UNIQUE (bet_id, version)
);

CREATE TABLE IF NOT EXISTS playbooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    slug TEXT,
    name TEXT NOT NULL UNIQUE,
    summary TEXT NOT NULL DEFAULT '',
    channel_tags TEXT NOT NULL DEFAULT '[]',
    audience_tags TEXT NOT NULL DEFAULT '[]',
    steps TEXT NOT NULL DEFAULT '[]',
    is_default INTEGER NOT NULL DEFAULT 1,
    source_bet_id INTEGER REFERENCES bets(id) ON DELETE SET NULL,
    source_hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    source_exposure_id INTEGER REFERENCES exposures(id) ON DELETE SET NULL,
    source_signal_id INTEGER REFERENCES signals(id) ON DELETE SET NULL,
    source_rationale TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('audience', 'channel')),
    slug TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (kind, slug)
);

CREATE TABLE IF NOT EXISTS hypothesis_tags (
    hypothesis_id INTEGER NOT NULL REFERENCES hypotheses(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (hypothesis_id, tag_id)
);

CREATE TABLE IF NOT EXISTS exposure_tags (
    exposure_id INTEGER NOT NULL REFERENCES exposures(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (exposure_id, tag_id)
);

CREATE TABLE IF NOT EXISTS signal_tags (
    signal_id INTEGER NOT NULL REFERENCES signals(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (signal_id, tag_id)
);

CREATE TABLE IF NOT EXISTS playbook_tags (
    playbook_id INTEGER NOT NULL REFERENCES playbooks(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (playbook_id, tag_id)
);

CREATE TABLE IF NOT EXISTS playbook_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    playbook_id INTEGER NOT NULL REFERENCES playbooks(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT '',
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS dismissed_recommendation_nudges (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    nudge_key TEXT NOT NULL,
    bet_slug TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    dismissed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TEXT,
    PRIMARY KEY (user_id, nudge_key)
);

CREATE TABLE IF NOT EXISTS portfolio_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    handle TEXT NOT NULL DEFAULT '',
    display_name TEXT NOT NULL DEFAULT '',
    bio TEXT NOT NULL DEFAULT '',
    links TEXT NOT NULL DEFAULT '[]',
    public_enabled INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS build_log_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    source_type TEXT,
    source_id INTEGER,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    published_at TEXT
);

CREATE TABLE IF NOT EXISTS build_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
    hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
    minutes INTEGER NOT NULL,
    summary TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slug TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    reference_url TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS asset_links (
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    target_type TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (asset_id, target_type, target_id)
);

CREATE TABLE IF NOT EXISTS asset_tags (
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (asset_id, tag_id)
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
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        return conn

    def bootstrap(self) -> None:
        with self.connect() as conn:
            self._reject_pre_auth_database(conn)
            conn.executescript(SCHEMA)
            self._migrate_schema(conn)
            self._seed_playbooks(conn)
            self._seed_playbook_taxonomy(conn)
            self._backfill_hypotheses(conn)
            self._backfill_ledger_hypotheses(conn)

    def _reject_pre_auth_database(self, conn: sqlite3.Connection) -> None:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if "users" in tables or not tables:
            return
        raise RuntimeError(
            "Existing pre-auth Betfolio SQLite data is incompatible with user ownership. "
            "Deploy with a fresh SQLite database or migrate the data before starting."
        )

    def _migrate_schema(self, conn: sqlite3.Connection) -> None:
        for table in (
            "tags",
            "bets",
            "exposures",
            "signals",
            "decisions",
            "hypotheses",
            "playbooks",
            "playbook_applications",
            "dismissed_recommendation_nudges",
            "portfolio_profiles",
            "build_log_entries",
            "build_sessions",
            "assets",
        ):
            self._add_column_if_missing(conn, table, "user_id", "INTEGER")
        self._add_column_if_missing(conn, "exposures", "hypothesis_id", "INTEGER")
        self._add_column_if_missing(conn, "signals", "hypothesis_id", "INTEGER")
        self._add_column_if_missing(conn, "playbooks", "slug", "TEXT")
        self._add_column_if_missing(conn, "playbooks", "summary", "TEXT NOT NULL DEFAULT ''")
        self._add_column_if_missing(conn, "playbooks", "source_bet_id", "INTEGER")
        self._add_column_if_missing(conn, "playbooks", "source_hypothesis_id", "INTEGER")
        self._add_column_if_missing(conn, "playbooks", "source_exposure_id", "INTEGER")
        self._add_column_if_missing(conn, "playbooks", "source_signal_id", "INTEGER")
        self._add_column_if_missing(
            conn,
            "playbooks",
            "source_rationale",
            "TEXT NOT NULL DEFAULT ''",
        )
        self._add_column_if_missing(
            conn,
            "playbooks",
            "created_at",
            "TEXT",
        )
        self._add_column_if_missing(
            conn,
            "playbooks",
            "updated_at",
            "TEXT",
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_playbooks_slug
            ON playbooks(slug)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS playbook_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                playbook_id INTEGER NOT NULL REFERENCES playbooks(id) ON DELETE CASCADE,
                bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
                hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
                notes TEXT NOT NULL DEFAULT '',
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS dismissed_recommendation_nudges (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                nudge_key TEXT NOT NULL,
                bet_slug TEXT NOT NULL DEFAULT '',
                reason TEXT NOT NULL DEFAULT '',
                dismissed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT,
                PRIMARY KEY (user_id, nudge_key)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS portfolio_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
                handle TEXT NOT NULL DEFAULT '',
                display_name TEXT NOT NULL DEFAULT '',
                bio TEXT NOT NULL DEFAULT '',
                links TEXT NOT NULL DEFAULT '[]',
                public_enabled INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS build_log_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
                hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
                source_type TEXT,
                source_id INTEGER,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                published_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_build_log_entries_bet_status
            ON build_log_entries(bet_id, status, published_at)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS build_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                bet_id INTEGER NOT NULL REFERENCES bets(id) ON DELETE CASCADE,
                hypothesis_id INTEGER REFERENCES hypotheses(id) ON DELETE SET NULL,
                minutes INTEGER NOT NULL,
                summary TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_build_sessions_bet_hypothesis
            ON build_sessions(bet_id, hypothesis_id, occurred_at)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                slug TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL,
                name TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL DEFAULT '',
                reference_url TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS asset_links (
                asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
                target_type TEXT NOT NULL,
                target_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (asset_id, target_type, target_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS asset_tags (
                asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
                tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
                PRIMARY KEY (asset_id, tag_id)
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_assets_kind_status
            ON assets(kind, status, updated_at)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_asset_links_target
            ON asset_links(target_type, target_id)
            """
        )
        self._backfill_playbook_slugs(conn)
        conn.execute("UPDATE playbooks SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
        conn.execute("UPDATE playbooks SET updated_at = CURRENT_TIMESTAMP WHERE updated_at IS NULL")
        self._create_ownership_indexes(conn)

    def _create_ownership_indexes(self, conn: sqlite3.Connection) -> None:
        for table in (
            "tags",
            "bets",
            "exposures",
            "signals",
            "decisions",
            "hypotheses",
            "playbooks",
            "playbook_applications",
            "dismissed_recommendation_nudges",
            "portfolio_profiles",
            "build_log_entries",
            "build_sessions",
            "assets",
        ):
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_user_id ON {table}(user_id)")
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_oauth_codes_user_client
            ON oauth_authorization_codes(user_id, client_id, expires_at)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_oauth_grants_user_client
            ON oauth_token_grants(user_id, client_id, revoked_at)
            """
        )

    def _add_column_if_missing(
        self,
        conn: sqlite3.Connection,
        table: str,
        column: str,
        definition: str,
    ) -> None:
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def _seed_playbooks(self, conn: sqlite3.Connection) -> None:
        for playbook in DEFAULT_PLAYBOOKS:
            conn.execute(
                """
                INSERT OR IGNORE INTO playbooks
                    (slug, name, channel_tags, audience_tags, steps, is_default)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    _tag_slug(str(playbook["name"])),
                    playbook["name"],
                    json.dumps(playbook["channel_tags"]),
                    json.dumps(playbook["audience_tags"]),
                    json.dumps(playbook["steps"]),
                ),
            )

    def _backfill_playbook_slugs(self, conn: sqlite3.Connection) -> None:
        rows = conn.execute(
            "SELECT id, name FROM playbooks WHERE slug IS NULL OR slug = ''"
        ).fetchall()
        for row in rows:
            conn.execute(
                "UPDATE playbooks SET slug = ? WHERE id = ?",
                (_tag_slug(str(row["name"])), row["id"]),
            )

    def _seed_playbook_taxonomy(self, conn: sqlite3.Connection) -> None:
        for playbook in DEFAULT_PLAYBOOKS:
            playbook_row = conn.execute(
                "SELECT id FROM playbooks WHERE name = ?",
                (playbook["name"],),
            ).fetchone()
            if playbook_row is None:
                continue
            for kind, key in (("audience", "audience_tags"), ("channel", "channel_tags")):
                for label in playbook[key]:
                    tag_id = self._upsert_seed_tag(conn, kind, label)
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO playbook_tags (playbook_id, tag_id)
                        VALUES (?, ?)
                        """,
                        (playbook_row["id"], tag_id),
                    )

    def _upsert_seed_tag(self, conn: sqlite3.Connection, kind: str, label: str) -> int:
        slug = _tag_slug(label)
        conn.execute(
            """
            INSERT OR IGNORE INTO tags (kind, slug, name)
            VALUES (?, ?, ?)
            """,
            (kind, slug, label.strip()),
        )
        row = conn.execute(
            "SELECT id FROM tags WHERE kind = ? AND slug = ?",
            (kind, slug),
        ).fetchone()
        if row is None:
            raise RuntimeError("Failed to seed taxonomy tag.")
        return int(row["id"])

    def _backfill_hypotheses(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            INSERT INTO hypotheses (
                user_id, bet_id, version, status, audience, pain, price_hypothesis,
                primary_channel, next_marketing_action, next_build_action, created_at
            )
            SELECT
                bets.user_id,
                bets.id,
                1,
                'active',
                bets.audience,
                bets.pain,
                bets.price_hypothesis,
                bets.primary_channel,
                bets.next_marketing_action,
                bets.next_build_action,
                bets.created_at
            FROM bets
            WHERE NOT EXISTS (
                SELECT 1 FROM hypotheses WHERE hypotheses.bet_id = bets.id
            )
            """
        )

    def _backfill_ledger_hypotheses(self, conn: sqlite3.Connection) -> None:
        for table in ("exposures", "signals"):
            conn.execute(
                f"""
                UPDATE {table}
                SET hypothesis_id = (
                    SELECT hypotheses.id
                    FROM hypotheses
                    WHERE hypotheses.bet_id = {table}.bet_id
                    ORDER BY hypotheses.version ASC
                    LIMIT 1
                )
                WHERE hypothesis_id IS NULL
                """
            )
            conn.execute(
                f"""
                UPDATE {table}
                SET user_id = (
                    SELECT bets.user_id
                    FROM bets
                    WHERE bets.id = {table}.bet_id
                )
                WHERE user_id IS NULL
                """
            )


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def _tag_slug(value: str) -> str:
    slug = "-".join(value.strip().lower().split())
    return "".join(character for character in slug if character.isalnum() or character == "-")
