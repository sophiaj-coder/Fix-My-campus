
import sqlite3
import urllib.request
from pathlib import Path

BASE = Path(__file__).parent
UPLOADS = BASE / "static" / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

# Each issue gets its OWN image URL and filename.
PHOTOS = {
    "Wi-Fi keeps disconnecting in the library":
        ("wifi.jpg", "photo-1519389950473-47ba0277781c"),

    "Projector not working in classroom":
        ("projector.jpg", "photo-1509062522246-3755977927d7"),

    "Water leakage near the washroom":
        ("water_leak.jpg", "photo-1607472586893-edb57bdc0e39"),

    "Broken chairs in the classroom":
        ("broken_chairs.jpg", "photo-1503602642458-232111445657"),

    "Lights flickering in the hostel corridor":
        ("hostel_lights.jpg", "photo-1511818966892-d7d671e672a2"),

    "Slow internet in the computer lab":
        ("computer_lab.jpg", "photo-1516321318423-f06f85e504b3"),

    "Dustbins overflowing near the sports ground":
        ("dustbins.jpg", "photo-1532996122724-e3c354a0b15b"),

    "Ceiling paint peeling in classroom":
        ("ceiling.jpg", "photo-1580582932707-520aed937b7b"),

    "Hostel bathroom tap leaking":
        ("hostel_tap.jpg", "photo-1620626011761-996317b8d101"),

    "Library air conditioning not cooling":
        ("library_ac.jpg", "photo-1497366754035-f200968a6e72"),

    "Broken desk in lecture hall":
        ("broken_desk.jpg", "photo-1497366811353-6870744d04b2"),

    "Streetlight near hostel entrance is off":
        ("streetlight.jpg", "photo-1519501025264-65ba15a82390"),

    "Water cooler needs cleaning":
        ("water_cooler.jpg", "photo-1544003484-3cd181d17917"),

    "Cracked floor tile near the library":
        ("cracked_tile.jpg", "photo-1511818966892-d7d671e672a2"),

    "Canteen handwash tap has low water pressure":
        ("handwash.jpg", "photo-1620626011761-996317b8d101"),

    "Network unavailable in seminar hall":
        ("seminar.jpg", "photo-1562774053-701939374585"),

    "Broken window latch in hostel room":
        ("window.jpg", "photo-1524230572899-a752b3835840"),

    "Waste accumulation behind the canteen":
        ("campus_waste.jpg", "photo-1532996122724-e3c354a0b15b"),
}

NO_PHOTO = [
    "Canteen drinking water dispenser not working",
    "Classroom switchboard needs repair",
]


def download_image(photo_id, filename):
    url = (
        f"https://images.unsplash.com/{photo_id}"
        "?auto=format&fit=crop&w=1200&q=85"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        content_type = response.headers.get("Content-Type", "")
        data = response.read()

    if not content_type.startswith("image/"):
        raise ValueError("Server did not return an image")

    if len(data) < 3000:
        raise ValueError("Image file is too small")

    (UPLOADS / filename).write_bytes(data)


def main():
    db = BASE / "fixmycampus.db"

    if not db.exists():
        print("Database not found!")
        return

    connection = sqlite3.connect(db)
    cursor = connection.cursor()

    success = 0
    failed = 0

    for title, (filename, photo_id) in PHOTOS.items():
        print("\nDownloading:", title)

        try:
            download_image(photo_id, filename)

            cursor.execute(
                "UPDATE issues SET before_image = ? WHERE title = ?",
                ("uploads/" + filename, title)
            )

            if cursor.rowcount:
                success += cursor.rowcount
                print("SUCCESS:", filename)
            else:
                print("Issue not found in database:", title)

            connection.commit()

        except Exception as error:
            failed += 1
            print("FAILED:", error)

    for title in NO_PHOTO:
        cursor.execute(
            "UPDATE issues SET before_image = NULL WHERE title = ?",
            (title,)
        )

    connection.commit()
    connection.close()

    print("\n========== COMPLETE ==========")
    print("Issues updated:", success)
    print("Failed images:", failed)
    print("Intentionally without photos:", len(NO_PHOTO))


if __name__ == "__main__":
    main()
