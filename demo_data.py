
"""
FixMyCampus - Complete Demo Dataset
Creates sample students, campus issues, upvotes and comments.

Safe to run multiple times:
Existing demo records are not duplicated.
"""

from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

from database import get_db_connection, init_db

DEMO_PASSWORD = "Demo@12345"


# ==========================================================
# 1. DEMO STUDENT ACCOUNTS
# ==========================================================

DEMO_USERS = [
    ("Aarav Sharma", "aarav.demo@fixmycampus.edu.in", "DEMO001"),
    ("Ananya Rao", "ananya.demo@fixmycampus.edu.in", "DEMO002"),
    ("Rohan Mehta", "rohan.demo@fixmycampus.edu.in", "DEMO003"),
    ("Diya Nair", "diya.demo@fixmycampus.edu.in", "DEMO004"),
    ("Kabir Verma", "kabir.demo@fixmycampus.edu.in", "DEMO005"),
    ("Ishita Das", "ishita.demo@fixmycampus.edu.in", "DEMO006"),
    ("Arjun Patel", "arjun.demo@fixmycampus.edu.in", "DEMO007"),
    ("Meera Joseph", "meera.demo@fixmycampus.edu.in", "DEMO008"),
]


# ==========================================================
# 2. ORIGINAL 20 DEMO ISSUES
# ==========================================================

DEMO_ISSUES = [

    (
        "Wi-Fi keeps disconnecting in the library",
        "Internet/Wi-Fi", "Library", "Reading Hall",
        "The campus Wi-Fi frequently disconnects while students are studying. The connection is especially unstable in the main reading area.",
        "In Progress", 1,
        "IT team has been notified and is checking the network."
    ),
    (
        "Projector not working in classroom",
        "Electrical", "CSE Department", "Room 204",
        "The classroom projector does not turn on. This is affecting lectures that require presentations and visual demonstrations.",
        "Pending", 2, ""
    ),
    (
        "Water leakage near the washroom",
        "Plumbing", "Main Block", "Ground Floor",
        "There appears to be a water leak near the washroom entrance. The floor remains wet and needs maintenance attention.",
        "In Progress", 3,
        "Maintenance staff have been informed."
    ),
    (
        "Broken chairs in the classroom",
        "Furniture", "Main Block", "Room 105",
        "Several chairs have loose legs and are uncomfortable to use. They need inspection and repair.",
        "Pending", 4, ""
    ),
    (
        "Canteen drinking water dispenser not working",
        "Plumbing", "Canteen", "Main Counter",
        "The drinking water dispenser is not dispensing water properly. Students are having difficulty accessing drinking water.",
        "Resolved", 7,
        "The dispenser has been repaired and tested."
    ),
    (
        "Lights flickering in the hostel corridor",
        "Electrical", "Hostel A", "Second Floor",
        "The corridor lights keep flickering in the evening. The lighting needs to be checked.",
        "Pending", 1, ""
    ),
    (
        "Slow internet in the computer lab",
        "Internet/Wi-Fi", "CSE Department", "Computer Lab 1",
        "Internet speeds are very slow in the computer lab, making it difficult to access online learning resources.",
        "In Progress", 5,
        "Network diagnostics are underway."
    ),
    (
        "Dustbins overflowing near the sports ground",
        "Cleanliness", "Sports Complex", "Ground Entrance",
        "The dustbins near the entrance are frequently overflowing. Regular waste collection is needed.",
        "Pending", 2, ""
    ),
    (
        "Ceiling paint peeling in classroom",
        "Civil/Structural", "Admin Block", "Room 12",
        "Paint is peeling from a section of the classroom ceiling. The area needs inspection and maintenance.",
        "Resolved", 10,
        "The affected section has been repaired."
    ),
    (
        "Hostel bathroom tap leaking",
        "Plumbing", "Hostel B", "First Floor",
        "A bathroom tap continues to leak even when fully closed. Please arrange a plumbing inspection.",
        "Pending", 6, ""
    ),
    (
        "Library air conditioning not cooling",
        "Electrical", "Library", "First Floor",
        "The air conditioning system is running but the room is not cooling properly.",
        "In Progress", 3,
        "Technician visit has been scheduled."
    ),
    (
        "Broken desk in lecture hall",
        "Furniture", "Main Block", "Lecture Hall 2",
        "One of the desks is damaged and cannot be used comfortably. It needs to be repaired or replaced.",
        "Resolved", 12,
        "The damaged desk has been replaced."
    ),
    (
        "Streetlight near hostel entrance is off",
        "Electrical", "Hostel A", "Main Entrance",
        "The outdoor light near the hostel entrance is not working after sunset. Please check the electrical connection.",
        "Pending", 2, ""
    ),
    (
        "Water cooler needs cleaning",
        "Cleanliness", "CSE Department", "Ground Floor",
        "The water cooler appears to need cleaning and maintenance. Please arrange a regular cleaning check.",
        "In Progress", 4,
        "Cleaning and maintenance have been requested."
    ),
    (
        "Cracked floor tile near the library",
        "Civil/Structural", "Library", "Entrance",
        "A floor tile near the library entrance is cracked and uneven. It should be repaired to prevent further damage.",
        "Pending", 8, ""
    ),
    (
        "Canteen handwash tap has low water pressure",
        "Plumbing", "Canteen", "Handwash Area",
        "The handwash tap has very low water pressure. Please check the plumbing.",
        "Resolved", 9,
        "Water pressure has been restored."
    ),
    (
        "Network unavailable in seminar hall",
        "Internet/Wi-Fi", "Admin Block", "Seminar Hall",
        "The Wi-Fi network is unavailable inside the seminar hall during presentations and events.",
        "Pending", 1, ""
    ),
    (
        "Broken window latch in hostel room",
        "Furniture", "Hostel B", "Room 218",
        "The window latch is damaged and does not close properly. Please arrange a repair.",
        "In Progress", 5,
        "Repair request has been forwarded."
    ),
    (
        "Waste accumulation behind the canteen",
        "Cleanliness", "Canteen", "Back Area",
        "Waste has accumulated behind the canteen. The area needs cleaning and regular monitoring.",
        "Resolved", 14,
        "The area has been cleaned."
    ),
    (
        "Classroom switchboard needs repair",
        "Electrical", "Main Block", "Room 302",
        "The classroom switchboard is not functioning correctly. Please have the electrical connections inspected.",
        "Pending", 3, ""
    ),
]


# ==========================================================
# 3. NEW 25 UNIQUE CAMPUS ISSUES
# ==========================================================

EXTRA_DEMO_ISSUES = [

    (
        "Campus directional signs are confusing",
        "Other", "Main Block", "Ground Floor",
        "The directional signs around the building are unclear, making it difficult for new students and visitors to locate departments.",
        "Pending", 2, ""
    ),
    (
        "First aid kit supplies are missing",
        "Other", "Sports Complex", "Reception",
        "The first aid kit is missing several basic supplies and needs to be restocked.",
        "In Progress", 3, "Administration has been informed."
    ),
    (
        "Library book return slot is jammed",
        "Other", "Library", "Entrance",
        "Students are unable to return books through the external return slot because its mechanism is jammed.",
        "Pending", 1, ""
    ),
    (
        "Auditorium seat numbering is faded",
        "Other", "Main Block", "Auditorium",
        "The seat numbers are difficult to read, causing confusion during college events and examinations.",
        "Resolved", 9, "Seat labels have been replaced."
    ),
    (
        "Lost and found collection point is missing",
        "Other", "Admin Block", "Reception",
        "Students need a clearly marked location to submit and collect lost belongings.",
        "Pending", 4, ""
    ),
    (
        "Sports scoreboard display is malfunctioning",
        "Electrical", "Sports Complex", "Main Ground",
        "The electronic scoreboard is not displaying match scores correctly during sports events.",
        "In Progress", 3, "Technical inspection is underway."
    ),
    (
        "College event registration QR code is outdated",
        "Other", "Main Block", "Notice Area",
        "The QR code displayed for event registration redirects students to an outdated registration page.",
        "Pending", 1, ""
    ),
    (
        "Accessible restroom signage is missing",
        "Other", "Main Block", "Ground Floor",
        "Clear signage is needed to help students and visitors locate accessible restroom facilities.",
        "Resolved", 8, "New directional signage installed."
    ),
    (
        "Library book catalogue computer is unavailable",
        "Other", "Library", "Reference Section",
        "The computer used to search the library catalogue is unavailable, making it harder to locate books.",
        "In Progress", 5, "Library support team is investigating."
    ),
    (
        "College notice boards contain outdated announcements",
        "Other", "CSE Department", "Department Corridor",
        "Several old announcements remain displayed and should be replaced with current academic information.",
        "Pending", 2, ""
    ),
    (
        "Examination seating charts are difficult to read",
        "Other", "Main Block", "Examination Hall",
        "The printed seating charts are poorly arranged and difficult to read during examination days.",
        "Resolved", 10, "Updated seating charts displayed."
    ),
    (
        "Campus garden requires landscaping",
        "Cleanliness", "Sports Complex", "Garden Area",
        "The garden area has overgrown plants and needs routine landscaping and maintenance.",
        "In Progress", 4, "Gardening work has been scheduled."
    ),
    (
        "Library book shelf labels are missing",
        "Other", "Library", "First Floor",
        "Several bookshelf labels are missing, making it difficult for students to identify book sections.",
        "Pending", 3, ""
    ),
    (
        "Canteen token display is not updating",
        "Electrical", "Canteen", "Service Counter",
        "The digital token display does not update correctly, causing confusion about food order collection.",
        "In Progress", 2, "Display system is being checked."
    ),
    (
        "College bus route information is outdated",
        "Other", "Admin Block", "Reception",
        "The displayed campus transport information contains outdated route details and needs updating.",
        "Pending", 5, ""
    ),
    (
        "Seminar hall seating layout blocks wheelchair access",
        "Furniture", "Main Block", "Seminar Hall",
        "The current seating arrangement leaves insufficient clear space for wheelchair access.",
        "Pending", 2, ""
    ),
    (
        "Laboratory equipment inventory labels are missing",
        "Other", "CSE Department", "Computer Lab 1",
        "Several equipment items do not have inventory identification labels, making tracking difficult.",
        "Resolved", 11, "Inventory labels have been added."
    ),
    (
        "Campus suggestion box is damaged",
        "Furniture", "Admin Block", "Reception",
        "The student suggestion box is damaged and cannot securely hold submitted feedback.",
        "Pending", 3, ""
    ),
    (
        "College event banner frames need maintenance",
        "Furniture", "Main Block", "Entrance",
        "The frames used for displaying college event banners need maintenance before upcoming events.",
        "In Progress", 4, "Maintenance request submitted."
    ),
    (
        "Library quiet zone signs are missing",
        "Other", "Library", "Reading Hall",
        "Students need visible quiet-zone reminders to help maintain a suitable study environment.",
        "Resolved", 7, "New signs have been displayed."
    ),
    (
        "Fire extinguisher inspection records are outdated",
        "Other", "Main Block", "Second Floor",
        "The inspection information displayed near the fire safety equipment needs verification and updating by the responsible team.",
        "Pending", 1, ""
    ),
    (
        "Campus garden benches lack accessibility space",
        "Civil/Structural", "Sports Complex", "Garden Area",
        "The garden seating layout needs designated clear spaces for wheelchair users.",
        "In Progress", 5, "Accessibility review requested."
    ),
    (
        "Student activity room lacks storage organization",
        "Furniture", "Main Block", "Activity Room",
        "Shared student activity materials have no organized storage arrangement, making them difficult to locate.",
        "Pending", 4, ""
    ),
    (
        "Department directory has outdated faculty information",
        "Other", "CSE Department", "Department Entrance",
        "The displayed faculty directory contains outdated information and needs to be updated.",
        "Resolved", 12, "Directory information updated."
    ),
    (
        "Campus recycling collection point is poorly marked",
        "Cleanliness", "Sports Complex", "Ground Entrance",
        "Students cannot easily identify the designated recycling collection point because its signage is unclear.",
        "Pending", 2, ""
    ),
]


# ==========================================================
# 4. DEMO COMMENTS
# ==========================================================

COMMENT_MESSAGES = [
    "This has been happening for a few days. Please look into it.",
    "Several students are facing the same problem.",
    "I hope the maintenance team can resolve this soon.",
    "Thanks for reporting this. It needs attention.",
    "This affects our daily classes. Please prioritize it.",
    "I noticed this issue too. Adding my support.",
]


# ==========================================================
# 5. CREATE DEMO USERS
# ==========================================================

def get_or_create_users(conn):

    user_ids = []

    for name, email, register_no in DEMO_USERS:

        existing = conn.execute(
            "SELECT user_id FROM users WHERE college_email = ?",
            (email,)
        ).fetchone()

        if existing:
            user_ids.append(existing["user_id"])
            continue

        cursor = conn.execute(
            """
            INSERT INTO users
            (full_name, college_email, register_no, password_hash, role)
            VALUES (?, ?, ?, ?, 'student')
            """,
            (
                name,
                email,
                register_no,
                generate_password_hash(DEMO_PASSWORD)
            )
        )

        user_ids.append(cursor.lastrowid)

    return user_ids


# ==========================================================
# 6. MAIN DEMO DATA FUNCTION
# ==========================================================

def add_demo_data():

    init_db()
    conn = get_db_connection()

    try:

        demo_user_ids = get_or_create_users(conn)

        added_issues = 0
        added_votes = 0
        added_comments = 0

        all_demo_issues = DEMO_ISSUES + EXTRA_DEMO_ISSUES

        for index, item in enumerate(all_demo_issues):

            (
                title, category, building, room,
                description, status, days_ago, remark
            ) = item

            reporter_id = demo_user_ids[
                index % len(demo_user_ids)
            ]

            created_at = (
                datetime.now() - timedelta(days=days_ago)
            ).strftime("%Y-%m-%d %H:%M:%S")

            existing = conn.execute(
                """
                SELECT issue_id FROM issues
                WHERE reported_by = ?
                AND title = ?
                AND description = ?
                """,
                (reporter_id, title, description)
            ).fetchone()

            if existing:
                issue_id = existing["issue_id"]

            else:

                resolved_at = None

                if status == "Resolved":
                    resolved_at = (
                        datetime.now() -
                        timedelta(days=max(days_ago - 2, 0))
                    ).strftime("%Y-%m-%d %H:%M:%S")

                cursor = conn.execute(
                    """
                    INSERT INTO issues (
                        reported_by,
                        title,
                        category,
                        building_name,
                        room_number,
                        description,
                        status,
                        admin_remark,
                        after_image,
                        created_at,
                        resolved_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reporter_id,
                        title,
                        category,
                        building,
                        room,
                        description,
                        status,
                        remark,
                        None,
                        created_at,
                        resolved_at
                    )
                )

                issue_id = cursor.lastrowid
                added_issues += 1

            # Add demo upvotes

            vote_count = 2 + (index % 7)

            for vote_index in range(vote_count):

                voter_id = demo_user_ids[
                    (index + vote_index + 1) % len(demo_user_ids)
                ]

                if voter_id == reporter_id:
                    continue

                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO upvotes
                    (issue_id, user_id)
                    VALUES (?, ?)
                    """,
                    (issue_id, voter_id)
                )

                if cursor.rowcount:
                    added_votes += 1

            # Keep upvote count consistent

            actual_votes = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM upvotes
                WHERE issue_id = ?
                """,
                (issue_id,)
            ).fetchone()["total"]

            conn.execute(
                """
                UPDATE issues
                SET upvote_count = ?
                WHERE issue_id = ?
                """,
                (actual_votes, issue_id)
            )

            # Add demo comments

            for comment_index in range(2):

                commenter_id = demo_user_ids[
                    (index + comment_index + 2) % len(demo_user_ids)
                ]

                message = COMMENT_MESSAGES[
                    (index + comment_index) % len(COMMENT_MESSAGES)
                ]

                comment_exists = conn.execute(
                    """
                    SELECT comment_id FROM comments
                    WHERE issue_id = ?
                    AND user_id = ?
                    AND message = ?
                    """,
                    (issue_id, commenter_id, message)
                ).fetchone()

                if not comment_exists:

                    conn.execute(
                        """
                        INSERT INTO comments
                        (issue_id, user_id, message)
                        VALUES (?, ?, ?)
                        """,
                        (issue_id, commenter_id, message)
                    )

                    added_comments += 1

        conn.commit()

        print("\n======================================")
        print("   FIXMYCAMPUS DEMO DATA CREATED")
        print("======================================")

        print(f"Total demo issue definitions: {len(all_demo_issues)}")
        print(f"New issues added:             {added_issues}")
        print(f"New votes added:              {added_votes}")
        print(f"New comments added:           {added_comments}")
        print(f"Demo accounts:                {len(DEMO_USERS)}")

        print("--------------------------------------")
        print("Demo password:", DEMO_PASSWORD)
        print("Demo email: aarav.demo@fixmycampus.edu.in")
        print("======================================\n")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================================
# 7. RUN SCRIPT
# ==========================================================

if __name__ == "__main__":
    add_demo_data()
