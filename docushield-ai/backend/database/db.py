"""SQLite connection management and schema initialisation."""
import os
import sqlite3
from contextlib import contextmanager

from flask import current_app, g, has_app_context

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name     TEXT    NOT NULL,
    stored_name       TEXT    NOT NULL UNIQUE,
    file_type         TEXT    NOT NULL,
    file_size         INTEGER NOT NULL,
    extracted_text    TEXT    NOT NULL,
    char_count        INTEGER NOT NULL,
    word_count        INTEGER NOT NULL,
    page_count        INTEGER,
    uploaded_by       TEXT,
    status            TEXT    NOT NULL DEFAULT 'uploaded',   -- uploaded | analyzed
    created_at        TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS analyses (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id       INTEGER NOT NULL UNIQUE REFERENCES documents(id) ON DELETE CASCADE,
    predicted_risk    TEXT    NOT NULL,
    confidence        REAL    NOT NULL,
    probabilities     TEXT    NOT NULL,   -- JSON {Low, Medium, High}
    explanation       TEXT    NOT NULL,   -- JSON {supporting, opposing}
    policy_alerts     TEXT    NOT NULL,   -- JSON list
    sensitive_data    TEXT    NOT NULL,   -- JSON list (masked values only)
    similar_documents TEXT    NOT NULL,   -- JSON list
    threshold_used    REAL    NOT NULL,
    review_required   INTEGER NOT NULL,
    review_reason     TEXT,
    review_status     TEXT    NOT NULL,   -- pending | reviewed | not_required
    model_version     TEXT,
    analyzed_at       TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS reviews (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id       INTEGER NOT NULL UNIQUE REFERENCES documents(id) ON DELETE CASCADE,
    ai_risk           TEXT    NOT NULL,
    final_risk        TEXT    NOT NULL,
    reviewer_name     TEXT,
    comment           TEXT,
    decided_at        TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS settings (
    key               TEXT PRIMARY KEY,
    value             TEXT NOT NULL,
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_documents_created ON documents(created_at);
CREATE INDEX IF NOT EXISTS idx_analyses_risk ON analyses(predicted_risk);
CREATE INDEX IF NOT EXISTS idx_analyses_review ON analyses(review_status);
"""


def _connect(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    """Return the request-scoped connection (created lazily)."""
    if "db" not in g:
        g.db = _connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    db = get_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db(app):
    with _connect(app.config["DATABASE_PATH"]) as conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
            ("confidence_threshold", str(app.config["DEFAULT_CONFIDENCE_THRESHOLD"])),
        )
    app.teardown_appcontext(close_db)


def db_ok():
    try:
        get_db().execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False
