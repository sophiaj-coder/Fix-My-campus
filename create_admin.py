
from database import get_db_connection
from werkzeug.security import generate_password_hash

# Change this to your chosen shared admin password.
ADMIN_PASSWORD = "muhehe"

ADMIN_EMAIL = "admin@fixmycampus.edu.in"
ADMIN_NAME = "FixMyCampus Admin"

conn = get_db_connection()

existing = conn.execute(
    "SELECT user_id FROM users WHERE college_email = ?",
    (ADMIN_EMAIL,)
).fetchone()

password_hash = generate_password_hash(ADMIN_PASSWORD)

if existing:
    conn.execute(
        """
        UPDATE users
        SET full_name = ?, password_hash = ?, role = 'admin'
        WHERE college_email = ?
        """,
        (ADMIN_NAME, password_hash, ADMIN_EMAIL)
    )
    print("Existing account updated to admin.")
else:
    conn.execute(
        """
        INSERT INTO users
        (full_name, college_email, register_no, password_hash, role)
        VALUES (?, ?, ?, ?, 'admin')
        """,
        (
            ADMIN_NAME,
            ADMIN_EMAIL,
            ADMIN_EMAIL,
            password_hash
        )
    )
    print("Permanent admin account created.")

conn.commit()
conn.close()

print("Admin email:", ADMIN_EMAIL)
print("Admin setup complete!")

