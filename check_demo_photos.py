
from database import get_db_connection

conn = get_db_connection()

rows = conn.execute("""
    SELECT
        i.issue_id,
        i.title,
        i.before_image,
        u.college_email
    FROM issues i
    JOIN users u ON i.reported_by = u.user_id
    WHERE u.college_email LIKE '%demo@fixmycampus.edu.in'
    ORDER BY i.issue_id
""").fetchall()

for row in rows:
    print(
        row["issue_id"],
        "|", row["title"],
        "|", row["before_image"],
        "|", row["college_email"]
    )

conn.close()
