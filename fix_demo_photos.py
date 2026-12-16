
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "fixmycampus.db"

# Issues that should intentionally have no photos
BLANK_ISSUES = [
    9, 10, 12, 13, 14,
    18, 20, 21, 26, 27,
    29, 31, 35
]


def main():
    if not DB_PATH.exists():
        print("ERROR: Database not found!")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    updated = 0

    for issue_id in BLANK_ISSUES:
        cursor.execute(
            "UPDATE issues SET before_image = NULL WHERE issue_id = ?",
            (issue_id,)
        )

        if cursor.rowcount:
            print(f"Photo removed from issue {issue_id}")
            updated += 1
        else:
            print(f"Issue {issue_id} not found")

    conn.commit()

    print("\n================================")
    print("PHOTO SETTINGS UPDATED")
    print("================================")
    print(f"Issues updated: {updated}")
    print("These issues will now have no photos.")

    conn.close()


if __name__ == "__main__":
    main()
