
import sqlite3
from pathlib import Path


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

DB_PATH = Path(__file__).parent / "fixmycampus.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==================================================
# INITIALIZE DATABASE
# ==================================================

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # USERS TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            college_email TEXT NOT NULL UNIQUE,
            register_no TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student'
                CHECK (role IN ('student', 'admin')),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    # CAMPUS ISSUES TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS issues (
            issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reported_by INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            building_name TEXT NOT NULL,
            room_number TEXT,
            description TEXT NOT NULL,
            before_image TEXT,
            after_image TEXT,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (
                    status IN (
                        'Pending',
                        'In Progress',
                        'Resolved'
                    )
                ),
            admin_remark TEXT,
            upvote_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            resolved_at TEXT,
            latitude REAL,
            longitude REAL,
            FOREIGN KEY (reported_by)
                REFERENCES users(user_id)
        )
    """)

    # UPVOTES TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS upvotes (
            upvote_id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE (issue_id, user_id),
            FOREIGN KEY (issue_id)
                REFERENCES issues(issue_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id)
                REFERENCES users(user_id) ON DELETE CASCADE
        )
    """)

    # COMMENTS TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (issue_id)
                REFERENCES issues(issue_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id)
                REFERENCES users(user_id) ON DELETE CASCADE
        )
    """)

    # ACTIVITY LOGS TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            issue_id INTEGER,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id)
                REFERENCES users(user_id) ON DELETE SET NULL,
            FOREIGN KEY (issue_id)
                REFERENCES issues(issue_id) ON DELETE CASCADE
        )
    """)

    # NOTIFICATIONS TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            issue_id INTEGER,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id)
                REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (issue_id)
                REFERENCES issues(issue_id) ON DELETE CASCADE
        )
    """)

    # CONTRIBUTIONS TABLE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS contributions (
            contribution_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            issue_id INTEGER,
            points INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id)
                REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (issue_id)
                REFERENCES issues(issue_id) ON DELETE SET NULL
        )
    """)

    # ==================================================
    # DATABASE MIGRATION
    # Adds map coordinates to older databases safely.
    # ==================================================

    existing_columns = {
        row["name"]
        for row in cur.execute(
            "PRAGMA table_info(issues)"
        ).fetchall()
    }

    if "latitude" not in existing_columns:
        cur.execute("""
            ALTER TABLE issues
            ADD COLUMN latitude REAL
        """)

    if "longitude" not in existing_columns:
        cur.execute("""
            ALTER TABLE issues
            ADD COLUMN longitude REAL
        """)

    # ==================================================
    # DATABASE INDEXES
    # ==================================================

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_issues_status
        ON issues(status)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_issues_building
        ON issues(building_name)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_issues_category
        ON issues(category)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_upvotes_issue
        ON upvotes(issue_id)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_comments_issue
        ON comments(issue_id)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_activity_created
        ON activity_logs(created_at)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_notifications_user
        ON notifications(user_id, is_read)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_contributions_user
        ON contributions(user_id)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_issues_coordinates
        ON issues(latitude, longitude)
    """)

    conn.commit()
    conn.close()


# ==================================================
# CAMPUS BUILDINGS
# ==================================================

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


# ==================================================
# ISSUE CATEGORIES
# ==================================================

CATEGORIES = [
    "Electrical",
    "Plumbing",
    "Furniture",
    "Internet/Wi-Fi",
    "Cleanliness",
    "Civil/Structural",
    "Other",
]


# ==================================================
# ISSUE STATUSES
# ==================================================

STATUSES = [
    "Pending",
    "In Progress",
    "Resolved"
]
