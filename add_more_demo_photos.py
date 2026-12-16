from pathlib import Path
from urllib.request import Request, urlopen
from database import get_db_connection

folder = Path("static/uploads")
folder.mkdir(parents=True, exist_ok=True)

demo_emails = [
    "aarav.demo@fixmycampus.edu.in",
    "ananya.demo@fixmycampus.edu.in",
    "rohan.demo@fixmycampus.edu.in",
    "diya.demo@fixmycampus.edu.in",
    "kabir.demo@fixmycampus.edu.in",
    "ishita.demo@fixmycampus.edu.in",
    "arjun.demo@fixmycampus.edu.in",
    "meera.demo@fixmycampus.edu.in",
]

photos = {
    "Canteen drinking water dispenser not working":
        ("demo_dispenser.jpg", "photo-1548839140-29a749e1cf4d"),

    "Slow internet in the computer lab":
        ("demo_computer_lab.jpg", "photo-1498050108023-c5249f4df085"),

    "Ceiling paint peeling in classroom":
        ("demo_ceiling.jpg", "photo-1509062522246-3755977927d7"),

    "Hostel bathroom tap leaking":
        ("demo_bathroom.jpg", "photo-1607472586893-edb57bdc0e39"),

    "Library air conditioning not cooling":
        ("demo_library.jpg", "photo-1497366754035-f200968a6e72"),

    "Broken desk in lecture hall":
        ("demo_desk.jpg", "photo-1505693416388-ac5ce068fe85"),

    "Streetlight near hostel entrance is off":
        ("demo_streetlight.jpg", "photo-1519608487953-e999c86e7455"),

    "Water cooler needs cleaning":
        ("demo_water_cooler.jpg", "photo-1548839140-29a749e1cf4d"),

    "Canteen handwash tap has low water pressure":
        ("demo_handwash.jpg", "photo-1607472586893-edb57bdc0e39"),

    "Network unavailable in seminar hall":
        ("demo_seminar.jpg", "photo-1516321318423-f06f85e504b3"),

    "Broken window latch in hostel room":
        ("demo_window.jpg", "photo-1481277542470-605612bd2d61"),

    "Waste accumulation behind the canteen":
        ("demo_waste.jpg", "photo-1532996122724-e3c354a0b15b"),
}

conn = get_db_connection()
updated = 0

try:
    placeholders = ",".join("?" for _ in demo_emails)

    for title, (filename, photo_id) in photos.items():
        destination = folder / filename

        if not destination.exists():
            url = (
                f"https://images.unsplash.com/{photo_id}"
                "?auto=format&fit=crop&w=1400&q=85"
            )

            print("Downloading:", filename)

            request = Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urlopen(request, timeout=40) as response:
                data = response.read()
                content_type = response.headers.get("Content-Type", "")

            if not content_type.startswith("image/"):
                raise ValueError(f"Not an image: {filename}")

            destination.write_bytes(data)

        cursor = conn.execute(
            f"""
            UPDATE issues
            SET before_image = ?
            WHERE title = ?
            AND before_image IS NULL
            AND reported_by IN (
                SELECT user_id FROM users
                WHERE college_email IN ({placeholders})
            )
            """,
            (f"uploads/{filename}", title, *demo_emails)
        )

        updated += cursor.rowcount

    conn.commit()
    print("\nSUCCESS! Additional photos attached:", updated)
    print("Total target: 18 issues with photos, 2 without.")

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
