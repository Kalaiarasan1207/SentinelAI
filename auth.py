"""
auth.py
--------
Username/password authentication for the SentinelAI web dashboard.

Storage backend automatically adapts to the environment:
  - If a DATABASE_URL environment variable is present (Render sets this
    automatically once a free Postgres database is attached), accounts are
    stored there. This is required on Render's free tier because its local
    disk is wiped every time the service redeploys, restarts, or spins down
    from inactivity - a plain SQLite file would silently lose every account.
  - Otherwise (e.g. running locally on your own machine), accounts are
    stored in a local users.db SQLite file, exactly as before. Nothing
    changes about local usage - no setup needed, same as always.

Either way, passwords are hashed with werkzeug's password hashing and are
never stored in plain text.
"""

import os
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = Path(__file__).parent / "users.db"
DATABASE_URL = os.environ.get("DATABASE_URL")


def _pg_connect():
    # Imported lazily so local/Windows use never needs psycopg2 installed -
    # it's only required (and only installed) when actually deployed on
    # Render with a Postgres database attached.
    import psycopg2
    return psycopg2.connect(DATABASE_URL, sslmode="require")


def init_db():
    if DATABASE_URL:
        conn = _pg_connect()
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        conn.close()
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        conn.close()


def create_user(username: str, password: str) -> tuple[bool, str]:
    """Returns (success, message)."""
    username = username.strip()
    if not username or not password:
        return False, "Username and password are required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    password_hash = generate_password_hash(password)

    if DATABASE_URL:
        import psycopg2
        conn = _pg_connect()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                (username, password_hash),
            )
            conn.commit()
            return True, "Account created."
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "That username is already taken."
        finally:
            conn.close()
    else:
        conn = sqlite3.connect(DB_PATH)
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            conn.commit()
            return True, "Account created."
        except sqlite3.IntegrityError:
            return False, "That username is already taken."
        finally:
            conn.close()


def verify_user(username: str, password: str) -> bool:
    username = username.strip()

    if DATABASE_URL:
        conn = _pg_connect()
        cur = conn.cursor()
        cur.execute("SELECT password_hash FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        conn.close()
    else:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

    if not row:
        return False
    return check_password_hash(row[0], password)


def user_exists(username: str) -> bool:
    username = username.strip()

    if DATABASE_URL:
        conn = _pg_connect()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        conn.close()
    else:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

    return row is not None
