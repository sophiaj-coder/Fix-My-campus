
import os
import sqlite3
import uuid
from pathlib import Path
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, jsonify
)

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from database import (
    get_db_connection,
    init_db,
    BUILDINGS,
    CATEGORIES,
    STATUSES
)


# ==================================================
# CONFIGURATION
# ==================================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "fixmycampus-dev-secret-change-me"
)

UPLOAD_FOLDER = Path(__file__).parent / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# ==================================================
# DATABASE MIGRATION
# ==================================================

def ensure_map_columns(conn):
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(issues)"
        ).fetchall()
    }

    if "latitude" not in columns:
        conn.execute(
            "ALTER TABLE issues ADD COLUMN latitude REAL"
        )

    if "longitude" not in columns:
        conn.execute(
            "ALTER TABLE issues ADD COLUMN longitude REAL"
        )

    conn.commit()


# ==================================================
# DATABASE INITIALIZATION + ADMIN SETUP
# ==================================================

def initialize_database():
    init_db()

    conn = get_db_connection()

    try:
        ensure_map_columns(conn)

        admin_email = os.environ.get(
            "FIXMYCAMPUS_ADMIN_EMAIL", ""
        ).strip().lower()

        admin_password = os.environ.get(
            "FIXMYCAMPUS_ADMIN_PASSWORD", ""
        )

        admin_name = os.environ.get(
            "FIXMYCAMPUS_ADMIN_NAME",
            "FixMyCampus Admin"
        )

        admin_register = os.environ.get(
            "FIXMYCAMPUS_ADMIN_REGISTER",
            "FMC-ADMIN-2026"
        )

        if admin_email and admin_password:

            existing = conn.execute(
                """
                SELECT user_id
                FROM users
                WHERE college_email = ?
                """,
                (admin_email,)
            ).fetchone()

            password_hash = generate_password_hash(
                admin_password
            )

            if existing:
                conn.execute(
                    """
                    UPDATE users
                    SET
                        full_name = ?,
                        password_hash = ?,
                        role = 'admin'
                    WHERE user_id = ?
                    """,
                    (
                        admin_name,
                        password_hash,
                        existing["user_id"]
                    )
                )

            else:
                conflict = conn.execute(
                    """
                    SELECT user_id
                    FROM users
                    WHERE register_no = ?
                    """,
                    (admin_register,)
                ).fetchone()

                if conflict:
                    raise RuntimeError(
                        "Admin registration number is already in use. "
                        "Set FIXMYCAMPUS_ADMIN_REGISTER to a unique value."
                    )

                conn.execute(
                    """
                    INSERT INTO users (
                        full_name,
                        college_email,
                        register_no,
                        password_hash,
                        role
                    )
                    VALUES (?, ?, ?, ?, 'admin')
                    """,
                    (
                        admin_name,
                        admin_email,
                        admin_register,
                        password_hash
                    )
                )

            conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==================================================
# CURRENT USER TEMPLATE CONTEXT
# ==================================================

@app.context_processor
def inject_current_user():
    if "user_id" not in session:
        return {"current_user": None}

    return {
        "current_user": {
            "user_id": session.get("user_id"),
            "full_name": session.get("full_name", "Student"),
            "role": session.get("role", "student")
        }
    }


# ==================================================
# HELPERS
# ==================================================

def allowed_file(filename):
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def save_uploaded_photo(file):
    if not file or not file.filename:
        return None

    if not allowed_file(file.filename):
        raise ValueError(
            "Use PNG, JPG, JPEG or WEBP images only."
        )

    extension = file.filename.rsplit(".", 1)[1].lower()

    filename = secure_filename(
        f"{uuid.uuid4().hex}.{extension}"
    )

    file.save(UPLOAD_FOLDER / filename)

    return f"uploads/{filename}"


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            flash("Admin access required.", "error")
            return redirect(url_for("dashboard"))

        return f(*args, **kwargs)

    return decorated_function


def get_issue_stats(conn):
    return conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(
                CASE WHEN status = 'Pending' THEN 1 ELSE 0 END
            ), 0) AS pending,
            COALESCE(SUM(
                CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END
            ), 0) AS in_progress,
            COALESCE(SUM(
                CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END
            ), 0) AS resolved
        FROM issues
        """
    ).fetchone()


# ==================================================
# ERROR HANDLER
# ==================================================

@app.errorhandler(413)
def file_too_large(error):
    flash(
        "Image is too large. Maximum upload size is 8 MB.",
        "error"
    )

    return redirect(
        request.referrer or url_for("dashboard")
    )


# ==================================================
# HOME
# ==================================================

@app.route("/")
def index():
    if "user_id" in session:
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ==================================================
# REGISTER
# ==================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        college_email = request.form.get(
            "college_email", ""
        ).strip().lower()

        register_no = request.form.get(
            "register_no", ""
        ).strip()

        password = request.form.get("password", "")

        if not all([
            full_name,
            college_email,
            register_no,
            password
        ]):
            flash("Please fill in all fields.", "error")

            return render_template(
                "register.html",
                form=request.form
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                """
                INSERT INTO users (
                    full_name,
                    college_email,
                    register_no,
                    password_hash,
                    role
                )
                VALUES (?, ?, ?, ?, 'student')
                """,
                (
                    full_name,
                    college_email,
                    register_no,
                    password_hash
                )
            )

            conn.commit()

            flash(
                "Registration successful. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash(
                "Email or registration number already exists.",
                "error"
            )

        finally:
            conn.close()

        return render_template(
            "register.html",
            form=request.form
        )

    return render_template("register.html", form={})


# ==================================================
# LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        college_email = request.form.get(
            "college_email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        conn = get_db_connection()

        try:
            user = conn.execute(
                """
                SELECT *
                FROM users
                WHERE college_email = ?
                """,
                (college_email,)
            ).fetchone()

        finally:
            conn.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# ==================================================
# LOGOUT
# ==================================================

@app.route("/logout")
def logout():
    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# ==================================================
# STUDENT DASHBOARD
# ==================================================

@app.route("/dashboard")
@login_required
def dashboard():

    search = request.args.get("search", "").strip()
    building = request.args.get("building", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    sort = request.args.get("sort", "latest").strip()

    conn = get_db_connection()

    try:
        stats = get_issue_stats(conn)

        query = """
            SELECT
                issues.*,
                users.full_name AS reporter_name,

                (
                    SELECT COUNT(*)
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                ) AS upvote_count,

                EXISTS (
                    SELECT 1
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                    AND upvotes.user_id = ?
                ) AS user_has_upvoted

            FROM issues

            JOIN users
                ON issues.reported_by = users.user_id

            WHERE 1=1
        """

        params = [session["user_id"]]

        if search:
            query += """
                AND (
                    issues.title LIKE ?
                    OR issues.description LIKE ?
                    OR issues.building_name LIKE ?
                )
            """

            term = f"%{search}%"
            params.extend([term, term, term])

        if building in BUILDINGS:
            query += " AND issues.building_name = ?"
            params.append(building)

        if category in CATEGORIES:
            query += " AND issues.category = ?"
            params.append(category)

        if status in STATUSES:
            query += " AND issues.status = ?"
            params.append(status)

        if sort == "popular":
            query += """
                ORDER BY upvote_count DESC, issues.issue_id DESC
            """
        else:
            query += " ORDER BY issues.issue_id DESC"

        issues = conn.execute(query, params).fetchall()

    finally:
        conn.close()

    return render_template(
        "dashboard.html",
        stats=stats,
        issues=issues,
        filters={
            "search": search,
            "building": building,
            "category": category,
            "status": status,
            "sort": sort
        },
        ALL_BUILDINGS=BUILDINGS,
        ALL_CATEGORIES=CATEGORIES,
        ALL_STATUSES=STATUSES
    )


# ==================================================
# REPORT ISSUE
# ==================================================

@app.route("/report", methods=["GET", "POST"])
@login_required
def report_issue():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()

        building_name = request.form.get(
            "building_name", ""
        ).strip()

        room_number = request.form.get(
            "room_number", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        latitude_raw = request.form.get(
            "latitude", ""
        ).strip()

        longitude_raw = request.form.get(
            "longitude", ""
        ).strip()

        if not all([
            title,
            category,
            building_name,
            description
        ]):

            flash(
                "Please complete all required fields.",
                "error"
            )

            return render_template(
                "report.html",
                form=request.form,
                buildings=BUILDINGS,
                categories=CATEGORIES,
                open_in_building=None
            )

        if category not in CATEGORIES:
            flash("Please select a valid category.", "error")
            return redirect(url_for("report_issue"))

        if building_name not in BUILDINGS:
            flash("Please select a valid building.", "error")
            return redirect(url_for("report_issue"))

        latitude = None
        longitude = None

        try:
            if latitude_raw or longitude_raw:

                if not latitude_raw or not longitude_raw:
                    raise ValueError

                latitude = float(latitude_raw)
                longitude = float(longitude_raw)

                if not (
                    -90 <= latitude <= 90
                    and -180 <= longitude <= 180
                ):
                    raise ValueError

        except ValueError:

            flash(
                "Please select a valid map location.",
                "error"
            )

            return render_template(
                "report.html",
                form=request.form,
                buildings=BUILDINGS,
                categories=CATEGORIES,
                open_in_building=None
            )

        try:
            photo = save_uploaded_photo(
                request.files.get("photo")
            )

        except ValueError as error:

            flash(str(error), "error")

            return render_template(
                "report.html",
                form=request.form,
                buildings=BUILDINGS,
                categories=CATEGORIES,
                open_in_building=None
            )

        conn = get_db_connection()

        try:
            ensure_map_columns(conn)

            conn.execute(
                """
                INSERT INTO issues (
                    reported_by,
                    title,
                    category,
                    building_name,
                    room_number,
                    description,
                    before_image,
                    status,
                    latitude,
                    longitude
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
                """,
                (
                    session["user_id"],
                    title,
                    category,
                    building_name,
                    room_number,
                    description,
                    photo,
                    latitude,
                    longitude
                )
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        flash(
            "Your issue has been reported successfully!",
            "success"
        )

        return redirect(url_for("my_issues"))

    return render_template(
        "report.html",
        buildings=BUILDINGS,
        categories=CATEGORIES,
        form={},
        open_in_building=None
    )


# ==================================================
# OPEN ISSUES API
# ==================================================

@app.route("/api/open-issues")
@login_required
def api_open_issues():

    building = request.args.get(
        "building", ""
    ).strip()

    conn = get_db_connection()

    try:
        issues = conn.execute(
            """
            SELECT
                issue_id,
                title,
                category,
                status,
                building_name
            FROM issues
            WHERE building_name = ?
            AND status != 'Resolved'
            ORDER BY issue_id DESC
            """,
            (building,)
        ).fetchall()

    finally:
        conn.close()

    return jsonify([
        dict(issue) for issue in issues
    ])


# ==================================================
# MY ISSUES
# ==================================================

@app.route("/my-issues")
@login_required
def my_issues():

    conn = get_db_connection()

    try:
        issues = conn.execute(
            """
            SELECT *
            FROM issues
            WHERE reported_by = ?
            ORDER BY issue_id DESC
            """,
            (session["user_id"],)
        ).fetchall()

    finally:
        conn.close()

    return render_template(
        "my_issues.html",
        issues=issues
    )


# ==================================================
# ISSUE DETAILS + COMMENTS
# ==================================================

@app.route(
    "/issue/<int:issue_id>",
    methods=["GET", "POST"]
)
@login_required
def issue_detail(issue_id):

    conn = get_db_connection()

    try:
        issue = conn.execute(
            """
            SELECT
                issues.*,
                users.full_name AS reporter_name,

                (
                    SELECT COUNT(*)
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                ) AS upvote_count,

                EXISTS (
                    SELECT 1
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                    AND upvotes.user_id = ?
                ) AS user_has_upvoted

            FROM issues

            JOIN users
                ON issues.reported_by = users.user_id

            WHERE issues.issue_id = ?
            """,
            (session["user_id"], issue_id)
        ).fetchone()

        if not issue:
            flash("Issue not found.", "error")
            return redirect(url_for("dashboard"))

        if request.method == "POST":

            message = request.form.get(
                "message", ""
            ).strip()

            if not message:
                flash("Please enter a comment.", "error")

            elif len(message) > 1000:
                flash(
                    "Your comment must be under 1000 characters.",
                    "error"
                )

            else:
                conn.execute(
                    """
                    INSERT INTO comments (
                        issue_id,
                        user_id,
                        message
                    )
                    VALUES (?, ?, ?)
                    """,
                    (issue_id, session["user_id"], message)
                )

                conn.commit()

                flash(
                    "Comment added successfully.",
                    "success"
                )

                return redirect(
                    url_for("issue_detail", issue_id=issue_id)
                )

        comments = conn.execute(
            """
            SELECT
                comments.*,
                users.full_name AS commenter_name

            FROM comments

            JOIN users
                ON comments.user_id = users.user_id

            WHERE comments.issue_id = ?

            ORDER BY comments.created_at ASC
            """,
            (issue_id,)
        ).fetchall()

    finally:
        conn.close()

    return render_template(
        "issue_detail.html",
        issue=issue,
        upvotes=issue["upvote_count"],
        comments=comments
    )


# ==================================================
# UPVOTE
# ==================================================

@app.route(
    "/issue/<int:issue_id>/upvote",
    methods=["POST"]
)
@login_required
def upvote(issue_id):

    conn = get_db_connection()

    try:
        issue = conn.execute(
            """
            SELECT issue_id
            FROM issues
            WHERE issue_id = ?
            """,
            (issue_id,)
        ).fetchone()

        if not issue:
            flash("Issue not found.", "error")
            return redirect(url_for("dashboard"))

        existing = conn.execute(
            """
            SELECT upvote_id
            FROM upvotes
            WHERE issue_id = ?
            AND user_id = ?
            """,
            (issue_id, session["user_id"])
        ).fetchone()

        if existing:
            conn.execute(
                """
                DELETE FROM upvotes
                WHERE issue_id = ?
                AND user_id = ?
                """,
                (issue_id, session["user_id"])
            )

        else:
            conn.execute(
                """
                INSERT INTO upvotes (issue_id, user_id)
                VALUES (?, ?)
                """,
                (issue_id, session["user_id"])
            )

        conn.execute(
            """
            UPDATE issues
            SET upvote_count = (
                SELECT COUNT(*)
                FROM upvotes
                WHERE upvotes.issue_id = issues.issue_id
            )
            WHERE issue_id = ?
            """,
            (issue_id,)
        )

        conn.commit()

    finally:
        conn.close()

    return redirect(
        request.referrer
        or url_for("issue_detail", issue_id=issue_id)
    )


# ==================================================
# CAMPUS MAP
# ==================================================

@app.route("/issues-map")
@login_required
def issues_map():

    conn = get_db_connection()

    try:
        ensure_map_columns(conn)

        rows = conn.execute(
            """
            SELECT
                issue_id,
                title,
                category,
                building_name,
                room_number,
                description,
                status,
                latitude,
                longitude

            FROM issues

            WHERE latitude IS NOT NULL
            AND longitude IS NOT NULL

            ORDER BY issue_id DESC
            """
        ).fetchall()

        issues = [dict(row) for row in rows]

    finally:
        conn.close()

    return render_template(
        "issues_map.html",
        issues=issues
    )


# ==================================================
# ADMIN DASHBOARD
# ==================================================

@app.route("/admin")
@admin_required
def admin_dashboard():

    status = request.args.get(
        "status", ""
    ).strip()

    building = request.args.get(
        "building", ""
    ).strip()

    priority_only = (
        request.args.get("priority_only") == "1"
    )

    conn = get_db_connection()

    try:
        stats = get_issue_stats(conn)

        query = """
            SELECT
                issues.*,
                users.full_name AS reporter_name,

                (
                    SELECT COUNT(*)
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                ) AS upvote_count

            FROM issues

            JOIN users
                ON issues.reported_by = users.user_id

            WHERE 1=1
        """

        params = []

        if status in STATUSES:
            query += " AND issues.status = ?"
            params.append(status)

        if building in BUILDINGS:
            query += " AND issues.building_name = ?"
            params.append(building)

        if priority_only:
            query += """
                AND (
                    SELECT COUNT(*)
                    FROM upvotes
                    WHERE upvotes.issue_id = issues.issue_id
                ) >= 3

                AND issues.status != 'Resolved'
            """

        query += " ORDER BY issues.issue_id DESC"

        issues = conn.execute(
            query, params
        ).fetchall()

    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        stats=stats,
        issues=issues,
        filters={
            "status": status,
            "building": building,
            "priority_only": priority_only
        },
        ALL_STATUSES=STATUSES,
        ALL_BUILDINGS=BUILDINGS
    )


# ==================================================
# ADMIN UPDATE ISSUE + AFTER PHOTO
# ==================================================

@app.route(
    "/admin/update-issue/<int:issue_id>",
    methods=["POST"]
)
@admin_required
def admin_update_issue(issue_id):

    status = request.form.get(
        "status", ""
    ).strip()

    admin_remark = request.form.get(
        "admin_remark", ""
    ).strip()

    if status not in STATUSES:
        flash("Invalid issue status.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    update_successful = False

    try:
        issue = conn.execute(
            """
            SELECT *
            FROM issues
            WHERE issue_id = ?
            """,
            (issue_id,)
        ).fetchone()

        if not issue:
            flash("Issue not found.", "error")
            return redirect(url_for("admin_dashboard"))

        after_image = issue["after_image"]

        uploaded_photo = request.files.get("after_photo")

        if uploaded_photo and uploaded_photo.filename:
            after_image = save_uploaded_photo(uploaded_photo)

        if status == "Resolved":
            resolved_at = (
                issue["resolved_at"]
                or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        else:
            resolved_at = None

        conn.execute(
            """
            UPDATE issues
            SET
                status = ?,
                admin_remark = ?,
                after_image = ?,
                resolved_at = ?
            WHERE issue_id = ?
            """,
            (
                status,
                admin_remark,
                after_image,
                resolved_at,
                issue_id
            )
        )

        conn.commit()
        update_successful = True

    except ValueError as error:
        conn.rollback()
        flash(str(error), "error")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    if update_successful:
        flash("Issue updated successfully.", "success")

    return redirect(url_for("admin_dashboard"))


# ==================================================
# INITIALIZE DATABASE ON APP STARTUP
# ==================================================

initialize_database()


# ==================================================
# START LOCAL DEVELOPMENT SERVER
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
