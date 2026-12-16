
from database import get_db_connection

photos = {
    "Wi-Fi keeps disconnecting in the library": "demo_wifi_lab.jpg",
    "Projector not working in classroom": "demo_projector.jpg",
    "Water leakage near the washroom": "demo_water_leak.jpg",
    "Broken chairs in the classroom": "demo_broken_chairs.jpg",
    "Lights flickering in the hostel corridor": "demo_hostel_corridor.jpg",
    "Dustbins overflowing near the sports ground": "demo_overflowing_bin.jpg",
    "Cracked floor tile near the library": "demo_cracked_tile.jpg",
}

conn = get_db_connection()

try:
    for title, filename in photos.items():
        conn.execute(
            """
            UPDATE issues
            SET before_image = ?
            WHERE title = ?
            AND before_image = ?
            """,
            (f"uploads/{filename}", title, filename)
        )

    conn.commit()
    print("All 7 image paths fixed successfully!")

finally:
    conn.close()
