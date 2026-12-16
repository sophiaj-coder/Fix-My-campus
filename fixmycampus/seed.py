"""
seed.py
-------
Standalone script to populate FixMyCampus with demo data so the app
looks populated for a viva/demo without manual data entry.

Run with:
    python seed.py

This WIPES and recreates the users, issues, upvotes, and comments
tables each time it's run, so it's safe to re-run whenever you want
a clean demo state.
"""

import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from database import get_db_connection, init_db

DEMO_PASSWORD = "Campus@123"


def reset_tables(conn):
    """Clear existing rows so re-running this script gives a clean demo state."""
    conn.execute("DELETE FROM comments")
    conn.execute("DELETE FROM upvotes")
    conn.execute("DELETE FROM issues")
    conn.execute("DELETE FROM users")
    conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('comments','upvotes','issues','users')")
    conn.commit()


def days_ago(n):
    return (datetime.utcnow() - timedelta(days=n)).strftime("%Y-%m-%d %H:%M:%S")


def seed():
    init_db()  # make sure tables exist first
    conn = get_db_connection()
    reset_tables(conn)

    # -----------------------------------------------------------------
    # Users: 1 admin + 3 students
    # -----------------------------------------------------------------
    users = [
        # (full_name, college_email, register_no, password, role)
        ("Admin Office", "admin@polaris.edu.in", "ADMIN001", DEMO_PASSWORD, "admin"),
        ("Shuban Mutagi", "shuban.mutagi@polaris.edu.in", "2025CSE0142", DEMO_PASSWORD, "student"),
        ("Ananya Rao", "ananya.rao@polaris.edu.in", "2025CSE0177", DEMO_PASSWORD, "student"),
        ("Rohit Deshpande", "rohit.deshpande@polaris.edu.in", "2025CSE0098", DEMO_PASSWORD, "student"),
    ]

    user_ids = {}
    for full_name, email, reg_no, password, role in users:
        cur = conn.execute(
            """INSERT INTO users (full_name, college_email, register_no, password_hash, role)
               VALUES (?, ?, ?, ?, ?)""",
            (full_name, email, reg_no, generate_password_hash(password), role),
        )
        user_ids[email] = cur.lastrowid
    conn.commit()

    admin_id = user_ids["admin@polaris.edu.in"]
    shuban_id = user_ids["shuban.mutagi@polaris.edu.in"]
    ananya_id = user_ids["ananya.rao@polaris.edu.in"]
    rohit_id = user_ids["rohit.deshpande@polaris.edu.in"]

    # -----------------------------------------------------------------
    # Issues: 12 realistic campus maintenance issues
    # -----------------------------------------------------------------
    issues = [
        # (reported_by, title, category, building, room, description, status, admin_remark, created_days_ago, resolved_days_ago)
        (shuban_id, "Broken ceiling fan in classroom", "Electrical", "Main Block", "204",
         "The ceiling fan in room 204 makes a loud grinding noise and barely spins. Needs replacement before summer.",
         "Pending", None, 6, None),

        (ananya_id, "Leaking water pipe near washroom", "Plumbing", "Hostel A", "2nd Floor",
         "There's a steady water leak from the pipe joint near the 2nd floor washroom, causing a slip hazard in the corridor.",
         "In Progress", "Plumber assigned, parts ordered. ETA 2 days.", 5, None),

        (rohit_id, "Wi-Fi extremely slow in library", "Internet/Wi-Fi", "Library", None,
         "Wi-Fi speeds drop below 1 Mbps every afternoon in the library reading hall, making it impossible to access e-resources.",
         "Pending", None, 4, None),

        (shuban_id, "Broken chairs in Lab 3", "Furniture", "CSE Department", "Lab 3",
         "At least 5 chairs in Lab 3 have broken backrests or missing wheels. Students are using damaged furniture during practicals.",
         "In Progress", "Carpenter inspected, repairing 3 and replacing 2 chairs.", 9, None),

        (ananya_id, "Overflowing garbage bins near canteen", "Cleanliness", "Canteen", None,
         "Garbage bins outside the canteen haven't been cleared in 2 days and are attracting flies. Needs urgent cleanup.",
         "Resolved", "Cleaning staff notified, bins cleared and schedule updated to twice daily.", 12, 10),

        (rohit_id, "Cracked flooring tile - tripping hazard", "Civil/Structural", "Admin Block", "Entrance",
         "A large floor tile near the admin block entrance is cracked and raised, and a student nearly tripped over it yesterday.",
         "Pending", None, 2, None),

        (shuban_id, "Short circuit sparks near switchboard", "Electrical", "Hostel B", "Ground Floor",
         "The switchboard near the ground floor common room sparks occasionally when switches are toggled. Possible fire hazard.",
         "In Progress", "Electrician visited, isolated the circuit pending full rewiring.", 3, None),

        (ananya_id, "No water supply in washroom", "Plumbing", "Sports Complex", "Changing Room",
         "There has been no water supply in the changing room washroom since yesterday morning, affecting students after practice.",
         "Resolved", "Valve was shut for maintenance elsewhere; supply restored and confirmed working.", 8, 7),

        (rohit_id, "Projector not working in seminar hall", "Electrical", "Main Block", "Seminar Hall",
         "The projector in the seminar hall won't power on. Several guest lectures this week need it.",
         "Pending", None, 1, None),

        (shuban_id, "Internet router down in Hostel A wing", "Internet/Wi-Fi", "Hostel A", "3rd Floor",
         "The Wi-Fi router on the 3rd floor of Hostel A has been offline for 3 days now, no connectivity for ~20 students.",
         "In Progress", "Replacement router requisitioned from IT stores.", 7, None),

        (ananya_id, "Damaged bench in outdoor seating area", "Furniture", "Sports Complex", None,
         "One of the outdoor benches near the basketball court has a broken plank and exposed nails - unsafe to sit on.",
         "Resolved", "Bench repaired and sanded down, nails removed.", 15, 13),

        (rohit_id, "Water seepage on department ceiling", "Civil/Structural", "CSE Department", "2nd Floor Corridor",
         "Visible water seepage and a growing damp patch on the ceiling of the 2nd floor corridor, likely from the floor above.",
         "Pending", None, 0, None),
    ]

    issue_ids = []
    for (reported_by, title, category, building, room, description,
         status, admin_remark, created_days, resolved_days) in issues:
        created_at = days_ago(created_days)
        resolved_at = days_ago(resolved_days) if resolved_days is not None else None

        cur = conn.execute(
            """INSERT INTO issues
               (reported_by, title, category, building_name, room_number, description,
                status, admin_remark, created_at, resolved_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (reported_by, title, category, building, room, description,
             status, admin_remark, created_at, resolved_at),
        )
        issue_ids.append(cur.lastrowid)
    conn.commit()

    # -----------------------------------------------------------------
    # Upvotes: scatter some upvotes across students so "Most Upvoted"
    # sorting and the admin "high priority" filter have something to show
    # -----------------------------------------------------------------
    student_ids = [shuban_id, ananya_id, rohit_id]
    upvote_pattern = {
        # issue index (0-based from `issues` list above) -> list of user ids upvoting it
        0: [ananya_id, rohit_id],
        1: [shuban_id, rohit_id],
        2: [shuban_id, ananya_id, rohit_id],
        3: [ananya_id],
        5: [shuban_id, ananya_id, rohit_id],
        6: [ananya_id, rohit_id],
        8: [shuban_id, ananya_id],
        9: [shuban_id],
        11: [shuban_id, ananya_id, rohit_id],
    }

    for idx, voters in upvote_pattern.items():
        issue_id = issue_ids[idx]
        for voter_id in voters:
            try:
                conn.execute(
                    "INSERT INTO upvotes (issue_id, user_id) VALUES (?, ?)",
                    (issue_id, voter_id),
                )
                conn.execute(
                    "UPDATE issues SET upvote_count = upvote_count + 1 WHERE issue_id = ?",
                    (issue_id,),
                )
            except sqlite3.IntegrityError:
                pass
    conn.commit()

    # -----------------------------------------------------------------
    # A few sample comments for realism
    # -----------------------------------------------------------------
    comments = [
        (issue_ids[1], shuban_id, "Same issue near the 1st floor washroom too, might be a shared pipeline."),
        (issue_ids[2], ananya_id, "Can confirm, had to tether my phone data to submit an assignment yesterday."),
        (issue_ids[3], rohit_id, "Please prioritize this, practicals start again next week."),
        (issue_ids[6], ananya_id, "This is genuinely dangerous, please get an electrician ASAP."),
    ]
    for issue_id, user_id, message in comments:
        conn.execute(
            "INSERT INTO comments (issue_id, user_id, message) VALUES (?, ?, ?)",
            (issue_id, user_id, message),
        )
    conn.commit()

    conn.close()

    # -----------------------------------------------------------------
    # Print demo credentials clearly
    # -----------------------------------------------------------------
    print("\n" + "=" * 60)
    print(" FixMyCampus - Database seeded successfully!")
    print("=" * 60)
    print(f" 12 issues, {len(users)} users, upvotes & comments created.\n")
    print(" DEMO LOGIN CREDENTIALS  (all passwords: {})".format(DEMO_PASSWORD))
    print("-" * 60)
    print(" ADMIN")
    print("   Email:    admin@polaris.edu.in")
    print(f"   Password: {DEMO_PASSWORD}")
    print("-" * 60)
    print(" STUDENTS")
    print("   1) shuban.mutagi@polaris.edu.in")
    print("   2) ananya.rao@polaris.edu.in")
    print("   3) rohit.deshpande@polaris.edu.in")
    print(f"   Password (all students): {DEMO_PASSWORD}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    seed()
