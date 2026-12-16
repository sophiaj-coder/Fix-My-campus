from database import get_db_connection

conn = get_db_connection()

users = conn.execute(
    "SELECT user_id, full_name, college_email, role FROM users"
).fetchall()

for user in users:
    print(dict(user))

conn.close()