"""
make_admin.py
-------------
One-off helper script: promotes an existing registered user to the
'admin' role. Run this from inside the fixmycampus project folder,
after the user has already registered normally via /register.

Usage:
    python make_admin.py your.email@college.edu.in
"""

import sys
from database import get_db_connection

if len(sys.argv) != 2:
    print("Usage: python make_admin.py <college_email>")
    sys.exit(1)

email = sys.argv[1].strip().lower()

conn = get_db_connection()
user = conn.execute("SELECT * FROM users WHERE college_email = ?", (email,)).fetchone()

if user is None:
    print(f"No user found with email '{email}'. Register that account first at /register.")
else:
    conn.execute("UPDATE users SET role = 'admin' WHERE college_email = ?", (email,))
    conn.commit()
    print(f"'{user['full_name']}' ({email}) is now an admin.")

conn.close()
