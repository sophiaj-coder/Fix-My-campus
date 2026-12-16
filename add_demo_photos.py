
"""
FixMyCampus - Add stock photos to selected demo issues.
Downloads selected Unsplash photos into static/uploads
and updates only the demo issues in the database.
"""

from pathlib import Path
from urllib.request import Request, urlopen

from database import get_db_connection, init_db


BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"

DEMO_EMAILS = [
    "aarav.demo@fixmycampus.edu.in",
    "ananya.demo@fixmycampus.edu.in",
    "rohan.demo@fixmycampus.edu.in",
    "diya.demo@fixmycampus.edu.in",
    "kabir.demo@fixmycampus.edu.in",
    "ishita.demo@fixmycampus.edu.in",
    "arjun.demo@fixmycampus.edu.in",
    "meera.demo@fixmycampus.edu.in",
]

# Issue title: (filename, Unsplash image URL)
PHOTOS = {
    "Wi-Fi keeps disconnecting in the library": (
        "demo_wifi_lab.jpg",
        "https://images.unsplash.com/photo-1719159381981-1327b22aff9b?auto=format&fit=crop&w=1400&q=85"
    ),

    "Projector not working in classroom": (
        "demo_projector.jpg",
        "https://images.unsplash.com/photo-1755548180503-7b6cdc36c0a5?auto=format&fit=crop&w=1400&q=85"
    ),

    "Water leakage near the washroom": (
        "demo_water_leak.jpg",
        "https://images.unsplash.com/photo-1720889589894-497c4f4f569e?auto=format&fit=crop&w=1400&q=85"
    ),

    "Broken chairs in the classroom": (
        "demo_broken_chairs.jpg",
        "https://images.unsplash.com/photo-1746862932791-03c1f78f62ff?auto=format&fit=crop&w=1400&q=85"
    ),

    "Lights flickering in the hostel corridor": (
        "demo_hostel_corridor.jpg",
        "https://images.unsplash.com/photo-1561824046-3197c18d5422?auto=format&fit=crop&w=1400&q=85"
    ),

    "Dustbins overflowing near the sports ground": (
        "demo_overflowing_bin.jpg",
        "https://images.unsplash.com/photo-1748368426672-9ec462933576?auto=format&fit=crop&w=1400&q=85"
    ),

    "Cracked floor tile near the library": (
        "demo_cracked_tile.jpg",
        "https://images.unsplash.com/photo-1669643219985-2e09fc31aa79?auto=format&fit=crop&w=1400&q=85"
    ),
}


def download_image(url, destination):
    request = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urlopen(request, timeout=40) as response:
        content = response.read()

    if not content:
        raise ValueError("Downloaded image is empty.")

    destination.write_bytes(content)


def add_photos():
    init_db()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    conn = get_db_connection()
    placeholders = ",".join("?" for _ in DEMO_EMAILS)

    try:
        updated = 0

        for issue_title, (filename, image_url) in PHOTOS.items():
            image_path = UPLOAD_DIR / filename

            # Download only if the image is not already present.
            if not image_path.exists():
                print(f"Downloading: {filename}")
                download_image(image_url, image_path)

            cursor = conn.execute(
                f"""
                UPDATE issues
                SET before_image = ?
                WHERE title = ?
                AND reported_by IN (
                    SELECT user_id FROM users
                    WHERE college_email IN ({placeholders})
                )
                AND (before_image IS NULL OR before_image = '')
                """,
                (filename, issue_title, *DEMO_EMAILS)
            )

            updated += cursor.rowcount

        conn.commit()

        print("\n================================")
        print("FIXMYCAMPUS PHOTOS UPDATED")
        print("================================")
        print("Photos downloaded:", len(PHOTOS))
        print("Issues updated:", updated)
        print("Image folder:", UPLOAD_DIR)
        print("================================\n")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    add_photos()
