"""CRUD for users and their game lists (SQLite).

Only app_id and weight are stored. Resolve game names to app_ids and check that
app_ids exist in the catalogue in the caller; this module doesn't know the games.

Failure behavior:
- not found                -> False / None / empty DataFrame (never raises)
- bad input (weight, name) -> ValueError
Keep these signatures when moving to PostgreSQL; only the internals change.
"""
import math
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

DB_PATH = r"data\users.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS user_games (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    app_id  INTEGER NOT NULL,
    weight  REAL    NOT NULL DEFAULT 1.0,
    PRIMARY KEY (user_id, app_id)
);
"""


@contextmanager
def _connect(db_path=DB_PATH):
    """Open a connection; commit on success, roll back on error, always close."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")   # off by default in SQLite, per connection
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path=DB_PATH):
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA)


# ---------- users ----------

def create_user(username, db_path=DB_PATH):
    """Create a user and return their user_id. ValueError if the name is empty or taken."""
    username = str(username).strip()
    if not username:
        raise ValueError("username can't be empty.")
    init_db(db_path)
    try:
        with _connect(db_path) as conn:
            cur = conn.execute("INSERT INTO users (username) VALUES (?)", (username,))
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"username {username!r} is already taken.") from None


def get_user(user_id, db_path=DB_PATH):
    """Return {'user_id', 'username'} or None."""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT user_id, username FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return dict(row) if row else None

def delete_user(user_id, db_path=DB_PATH):
    """Delete a user and all their games. Returns True if the user existed."""
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        return cur.rowcount > 0


# ---------- a user's games ----------

def list_games(user_id, db_path=DB_PATH):
    """A user's games as a DataFrame with columns app_id, name, weight.

    'name' is always empty (None); it's there so the result can go straight into
    user_recommend.recommend_for_user. Empty DataFrame if the user has no games
    or doesn't exist (check with get_user if you need to tell them apart).
    """
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT app_id, weight FROM user_games WHERE user_id = ? ORDER BY app_id",
            (user_id,),
        ).fetchall()
    games = pd.DataFrame(
        [(r["app_id"], r["weight"]) for r in rows], columns=["app_id", "weight"]
    )
    games["app_id"] = games["app_id"].astype("int64")
    games.insert(1, "name", None)
    
    return games


def set_game(user_id, app_id, weight=1.0, db_path=DB_PATH):
    """Add a game or update its weight (upsert).

    Returns True if saved, False if the user doesn't exist.
    ValueError if app_id isn't an integer or weight isn't a number >= 0.
    """
    try:
        app_id = int(app_id)
        weight = float(weight)
    except (TypeError, ValueError):
        raise ValueError("app_id must be an integer and weight a number.") from None
    if not math.isfinite(weight) or weight < 0:
        raise ValueError("weight must be a finite number >= 0.")

    init_db(db_path)
    with _connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,)).fetchone() is None:
            return False
        conn.execute(
            """
            INSERT INTO user_games (user_id, app_id, weight) VALUES (?, ?, ?)
            ON CONFLICT (user_id, app_id) DO UPDATE SET weight = excluded.weight
            """,
            (user_id, app_id, weight),
        )
    return True


def remove_game(user_id, app_id, db_path=DB_PATH):
    """Remove one game from a user's list. Returns True if it was there."""
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM user_games WHERE user_id = ? AND app_id = ?",
            (user_id, int(app_id)),
        )
        return cur.rowcount > 0
def list_users(db_path=DB_PATH):
    """All users as [{'user_id', 'username'}], sorted by username."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT user_id, username FROM users ORDER BY username"
        ).fetchall()
    return [dict(r) for r in rows]