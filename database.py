"""
database.py
------------
All database setup and connection logic for FixMyCampus lives here.

We use plain sqlite3 (no ORM) so the whole data layer stays in one
small, readable file - easy for a 2-person team to explain in a viva.
"""

import sqlite3
from pathlib import Path

# The SQLite database file lives at the project root.
DB_PATH = Path(__file__).parent / "fixmycampus.db"


def get_db_connection():
    """
    Open a new connection to the SQLite database.

    `row_factory = sqlite3.Row` lets us access columns by name
    (e.g. row['title']) instead of only by index, which makes the
    Flask route code much easier to read.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enforce foreign key constraints (SQLite has them off by default).
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """
    Create every table if it does not already exist, and make sure
    helpful indexes are in place. Safe to call every time the app
    starts - CREATE TABLE IF NOT EXISTS never wipes existing data.
    """
    conn = get_db_connection()
    cur = conn.cursor()

    # ---------------------------------------------------------------
    # users
    # ---------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name      TEXT NOT NULL,
            college_email  TEXT NOT NULL UNIQUE,
            register_no    TEXT NOT NULL UNIQUE,
            password_hash  TEXT NOT NULL,
            role           TEXT NOT NULL DEFAULT 'student'
                           CHECK (role IN ('student', 'admin')),
            created_at     TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )

    # ---------------------------------------------------------------
    # issues
    # ---------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS issues (
            issue_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            reported_by    INTEGER NOT NULL,
            title          TEXT NOT NULL,
            category       TEXT NOT NULL,
            building_name  TEXT NOT NULL,
            room_number    TEXT,
            description    TEXT NOT NULL,
            before_image   TEXT,
            after_image    TEXT,
            status         TEXT NOT NULL DEFAULT 'Pending'
                           CHECK (status IN ('Pending', 'In Progress', 'Resolved')),
            admin_remark   TEXT,
            upvote_count   INTEGER NOT NULL DEFAULT 0,
            created_at     TEXT NOT NULL DEFAULT (datetime('now')),
            resolved_at    TEXT,
            FOREIGN KEY (reported_by) REFERENCES users (user_id)
        )
        """
    )

    # ---------------------------------------------------------------
    # upvotes  (one upvote per user per issue, enforced by UNIQUE)
    # ---------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS upvotes (
            upvote_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id    INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE (issue_id, user_id),
            FOREIGN KEY (issue_id) REFERENCES issues (issue_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        )
        """
    )

    # ---------------------------------------------------------------
    # comments
    # ---------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS comments (
            comment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id    INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            message     TEXT NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (issue_id) REFERENCES issues (issue_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        )
        """
    )

    # Helpful indexes for the dashboard's filter/sort queries.
    cur.execute("CREATE INDEX IF NOT EXISTS idx_issues_status ON issues (status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_issues_building ON issues (building_name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_issues_category ON issues (category)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_upvotes_issue ON upvotes (issue_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comments_issue ON comments (issue_id)")

    conn.commit()
    conn.close()


# Fixed list of campus buildings and issue categories, shared by the
# report form, the dashboard filters, and seed.py so they never drift
# out of sync.
BUILDINGS = [
    "Main Block",
    "Library",
    "Hostel A",
    "Hostel B",
    "Canteen",
    "Sports Complex",
    "Admin Block",
    "CSE Department",
]

CATEGORIES = [
    "Electrical",
    "Plumbing",
    "Furniture",
    "Internet/Wi-Fi",
    "Cleanliness",
    "Civil/Structural",
    "Other",
]

STATUSES = ["Pending", "In Progress", "Resolved"]
