"""
app.py
------
FixMyCampus - Campus Issue & Maintenance Tracker.

Flask application. All routes live here; the database layer is in
database.py. Keeping everything in one app.py (instead of blueprints)
is a deliberate choice for a small 2-person student project - it's
easier to read top-to-bottom and explain in a viva.
"""

import os
import re
import sqlite3
from datetime import datetime

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    abort,
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from database import get_db_connection, init_db, BUILDINGS, CATEGORIES, STATUSES

# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = "fixmycampus-dev-secret-key-change-me"
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB max upload

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

# Only college-style email addresses are accepted at registration.
# Accepts e.g. shuban@polaris.edu.in, s123@college.ac.in, name@univ.edu
COLLEGE_EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(edu|ac\.in|edu\.in)$", re.IGNORECASE
)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_image(file_storage, issue_id_hint="new"):
    """
    Save an uploaded image to static/uploads with a secure, unique
    filename. Returns the relative path to store in SQLite, or None
    if no valid file was provided.
    """
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        flash("Only image files (png, jpg, jpeg, gif, webp) are allowed.", "error")
        return None

    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[1].lower()
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    filename = f"{issue_id_hint}_{timestamp}.{ext}"
    full_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(full_path)
    return f"uploads/{filename}"


def current_user():
    """Return the logged-in user's row, or None."""
    if "user_id" not in session:
        return None
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE user_id = ?", (session["user_id"],)
    ).fetchone()
    conn.close()
    return user


@app.context_processor
def inject_user():
    """Makes `current_user` and category/building lists available in
    every template without repeating the query in every route."""
    return {
        "current_user": current_user(),
        "ALL_BUILDINGS": BUILDINGS,
        "ALL_CATEGORIES": CATEGORIES,
        "ALL_STATUSES": STATUSES,
    }


# ---------------------------------------------------------------------------
# Decorators for route protection
# ---------------------------------------------------------------------------
def login_required(view_func):
    from functools import wraps

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped_view


def admin_required(view_func):
    from functools import wraps

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        if session.get("role") != "admin":
            flash("You do not have permission to view that page.", "error")
            return redirect(url_for("dashboard"))
        return view_func(*args, **kwargs)

    return wrapped_view


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        college_email = request.form.get("college_email", "").strip().lower()
        register_no = request.form.get("register_no", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if not full_name:
            errors.append("Full name is required.")
        if not COLLEGE_EMAIL_PATTERN.match(college_email):
            errors.append(
                "Please use a valid college email address (e.g. name@college.edu.in)."
            )
        if not register_no:
            errors.append("Register number is required.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html", form=request.form)

        conn = get_db_connection()
        try:
            conn.execute(
                """INSERT INTO users (full_name, college_email, register_no, password_hash, role)
                   VALUES (?, ?, ?, ?, 'student')""",
                (full_name, college_email, register_no, generate_password_hash(password)),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            flash(
                "An account with that college email or register number already exists.",
                "error",
            )
            conn.close()
            return render_template("register.html", form=request.form)
        conn.close()

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        college_email = request.form.get("college_email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE college_email = ?", (college_email,)
        ).fetchone()
        conn.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['full_name']}!", "success")

        next_page = request.args.get("next")
        if next_page:
            return redirect(next_page)
        return redirect(url_for("admin_dashboard") if user["role"] == "admin" else url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard / live feed
# ---------------------------------------------------------------------------
@app.route("/")
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()

    search = request.args.get("search", "").strip()
    building = request.args.get("building", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    sort = request.args.get("sort", "newest")

    query = """
        SELECT issues.*, users.full_name AS reporter_name,
               EXISTS(
                   SELECT 1 FROM upvotes
                   WHERE upvotes.issue_id = issues.issue_id
                   AND upvotes.user_id = ?
               ) AS user_has_upvoted
        FROM issues
        JOIN users ON users.user_id = issues.reported_by
        WHERE 1=1
    """
    params = [session["user_id"]]

    if search:
        query += " AND (issues.title LIKE ? OR issues.description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    if building:
        query += " AND issues.building_name = ?"
        params.append(building)
    if category:
        query += " AND issues.category = ?"
        params.append(category)
    if status:
        query += " AND issues.status = ?"
        params.append(status)

    if sort == "upvoted":
        query += " ORDER BY issues.upvote_count DESC, issues.created_at DESC"
    else:
        query += " ORDER BY issues.created_at DESC"

    issues = conn.execute(query, params).fetchall()

    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved
        FROM issues
        """
    ).fetchone()

    conn.close()

    return render_template(
        "dashboard.html",
        issues=issues,
        stats=stats,
        filters={
            "search": search,
            "building": building,
            "category": category,
            "status": status,
            "sort": sort,
        },
    )


# ---------------------------------------------------------------------------
# Report a new issue
# ---------------------------------------------------------------------------
@app.route("/report", methods=["GET", "POST"])
@login_required
def report_issue():
    conn = get_db_connection()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        building_name = request.form.get("building_name", "").strip()
        room_number = request.form.get("room_number", "").strip()
        description = request.form.get("description", "").strip()
        photo = request.files.get("photo")

        errors = []
        if not title:
            errors.append("Please give the issue a short title.")
        if category not in CATEGORIES:
            errors.append("Please select a valid category.")
        if building_name not in BUILDINGS:
            errors.append("Please select a valid building.")
        if not description:
            errors.append("Please describe the issue.")

        if errors:
            for e in errors:
                flash(e, "error")
            open_in_building = conn.execute(
                """SELECT COUNT(*) AS cnt FROM issues
                   WHERE building_name = ? AND status != 'Resolved'""",
                (building_name,),
            ).fetchone() if building_name else None
            conn.close()
            return render_template(
                "report.html", form=request.form, open_in_building=open_in_building
            )

        before_image = save_uploaded_image(photo)

        cur = conn.execute(
            """INSERT INTO issues
               (reported_by, title, category, building_name, room_number, description, before_image, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending')""",
            (
                session["user_id"],
                title,
                category,
                building_name,
                room_number,
                description,
                before_image,
            ),
        )
        conn.commit()
        new_issue_id = cur.lastrowid
        conn.close()

        flash("Issue reported successfully. Thank you for helping improve campus!", "success")
        return redirect(url_for("issue_detail", issue_id=new_issue_id))

    # GET: if a building is pre-selected via query string, show a notice
    # about existing open issues there (dynamic check happens client-side
    # too, via the /api/open-issues endpoint).
    conn.close()
    return render_template("report.html", form={}, open_in_building=None)


@app.route("/api/open-issues")
@login_required
def api_open_issues():
    """
    Lightweight JSON endpoint used by the report form's JavaScript to
    show a live notice: "There are already N open issues reported in
    this building" as soon as the student picks a building.
    """
    building_name = request.args.get("building", "").strip()
    if building_name not in BUILDINGS:
        return jsonify({"count": 0, "issues": []})

    conn = get_db_connection()
    rows = conn.execute(
        """SELECT issue_id, title, status FROM issues
           WHERE building_name = ? AND status != 'Resolved'
           ORDER BY created_at DESC LIMIT 5""",
        (building_name,),
    ).fetchall()
    count = conn.execute(
        """SELECT COUNT(*) AS cnt FROM issues
           WHERE building_name = ? AND status != 'Resolved'""",
        (building_name,),
    ).fetchone()["cnt"]
    conn.close()

    return jsonify(
        {
            "count": count,
            "issues": [dict(r) for r in rows],
        }
    )


# ---------------------------------------------------------------------------
# Upvoting (JSON API, no page reload)
# ---------------------------------------------------------------------------
@app.route("/upvote/<int:issue_id>", methods=["POST"])
@login_required
def upvote(issue_id):
    conn = get_db_connection()
    issue = conn.execute(
        "SELECT issue_id FROM issues WHERE issue_id = ?", (issue_id,)
    ).fetchone()
    if issue is None:
        conn.close()
        return jsonify({"error": "Issue not found"}), 404

    user_id = session["user_id"]
    existing = conn.execute(
        "SELECT upvote_id FROM upvotes WHERE issue_id = ? AND user_id = ?",
        (issue_id, user_id),
    ).fetchone()

    try:
        if existing:
            # Toggle off.
            conn.execute("DELETE FROM upvotes WHERE upvote_id = ?", (existing["upvote_id"],))
            conn.execute(
                "UPDATE issues SET upvote_count = upvote_count - 1 WHERE issue_id = ?",
                (issue_id,),
            )
            user_has_upvoted = False
        else:
            # Toggle on.
            conn.execute(
                "INSERT INTO upvotes (issue_id, user_id) VALUES (?, ?)",
                (issue_id, user_id),
            )
            conn.execute(
                "UPDATE issues SET upvote_count = upvote_count + 1 WHERE issue_id = ?",
                (issue_id,),
            )
            user_has_upvoted = True
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Could not update upvote"}), 409

    new_count = conn.execute(
        "SELECT upvote_count FROM issues WHERE issue_id = ?", (issue_id,)
    ).fetchone()["upvote_count"]
    conn.close()

    return jsonify({"upvote_count": new_count, "user_has_upvoted": user_has_upvoted})


# ---------------------------------------------------------------------------
# Issue detail + comments
# ---------------------------------------------------------------------------
@app.route("/issue/<int:issue_id>", methods=["GET", "POST"])
@login_required
def issue_detail(issue_id):
    conn = get_db_connection()

    if request.method == "POST":
        message = request.form.get("message", "").strip()
        if message:
            conn.execute(
                "INSERT INTO comments (issue_id, user_id, message) VALUES (?, ?, ?)",
                (issue_id, session["user_id"], message),
            )
            conn.commit()
            flash("Comment added.", "success")
        else:
            flash("Comment cannot be empty.", "error")
        conn.close()
        return redirect(url_for("issue_detail", issue_id=issue_id))

    issue = conn.execute(
        """SELECT issues.*, users.full_name AS reporter_name,
                  EXISTS(
                      SELECT 1 FROM upvotes
                      WHERE upvotes.issue_id = issues.issue_id
                      AND upvotes.user_id = ?
                  ) AS user_has_upvoted
           FROM issues
           JOIN users ON users.user_id = issues.reported_by
           WHERE issues.issue_id = ?""",
        (session["user_id"], issue_id),
    ).fetchone()

    if issue is None:
        conn.close()
        abort(404)

    comments = conn.execute(
        """SELECT comments.*, users.full_name AS commenter_name
           FROM comments
           JOIN users ON users.user_id = comments.user_id
           WHERE issue_id = ?
           ORDER BY comments.created_at ASC""",
        (issue_id,),
    ).fetchall()

    conn.close()
    return render_template("issue_detail.html", issue=issue, comments=comments)


# ---------------------------------------------------------------------------
# My Issues
# ---------------------------------------------------------------------------
@app.route("/my-issues")
@login_required
def my_issues():
    conn = get_db_connection()
    user_id = session["user_id"]

    reported = conn.execute(
        """SELECT issues.*, users.full_name AS reporter_name,
                  EXISTS(
                      SELECT 1 FROM upvotes
                      WHERE upvotes.issue_id = issues.issue_id AND upvotes.user_id = ?
                  ) AS user_has_upvoted
           FROM issues
           JOIN users ON users.user_id = issues.reported_by
           WHERE issues.reported_by = ?
           ORDER BY issues.created_at DESC""",
        (user_id, user_id),
    ).fetchall()

    upvoted = conn.execute(
        """SELECT issues.*, users.full_name AS reporter_name,
                  1 AS user_has_upvoted
           FROM issues
           JOIN upvotes ON upvotes.issue_id = issues.issue_id
           JOIN users ON users.user_id = issues.reported_by
           WHERE upvotes.user_id = ? AND issues.reported_by != ?
           ORDER BY issues.created_at DESC""",
        (user_id, user_id),
    ).fetchall()

    conn.close()
    return render_template("my_issues.html", reported=reported, upvoted=upvoted)


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------
@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db_connection()

    status = request.args.get("status", "").strip()
    building = request.args.get("building", "").strip()
    priority_only = request.args.get("priority_only", "")

    query = """
        SELECT issues.*, users.full_name AS reporter_name
        FROM issues
        JOIN users ON users.user_id = issues.reported_by
        WHERE 1=1
    """
    params = []
    if status:
        query += " AND issues.status = ?"
        params.append(status)
    if building:
        query += " AND issues.building_name = ?"
        params.append(building)
    if priority_only:
        # "High priority" = 3 or more upvotes and still unresolved.
        query += " AND issues.upvote_count >= 3 AND issues.status != 'Resolved'"

    query += " ORDER BY issues.upvote_count DESC, issues.created_at DESC"

    issues = conn.execute(query, params).fetchall()

    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved
        FROM issues
        """
    ).fetchone()

    conn.close()
    return render_template(
        "admin.html",
        issues=issues,
        stats=stats,
        filters={"status": status, "building": building, "priority_only": priority_only},
    )


@app.route("/admin/issue/<int:issue_id>/update", methods=["POST"])
@admin_required
def admin_update_issue(issue_id):
    conn = get_db_connection()
    issue = conn.execute("SELECT * FROM issues WHERE issue_id = ?", (issue_id,)).fetchone()
    if issue is None:
        conn.close()
        abort(404)

    new_status = request.form.get("status", "").strip()
    admin_remark = request.form.get("admin_remark", "").strip()
    after_photo = request.files.get("after_photo")

    if new_status not in STATUSES:
        flash("Invalid status selected.", "error")
        conn.close()
        return redirect(url_for("admin_dashboard"))

    after_image = save_uploaded_image(after_photo, issue_id_hint=f"{issue_id}_after")

    resolved_at = issue["resolved_at"]
    if new_status == "Resolved" and issue["status"] != "Resolved":
        resolved_at = datetime.utcnow().isoformat(sep=" ", timespec="seconds")
    elif new_status != "Resolved":
        resolved_at = None

    if after_image:
        conn.execute(
            """UPDATE issues
               SET status = ?, admin_remark = ?, after_image = ?, resolved_at = ?
               WHERE issue_id = ?""",
            (new_status, admin_remark, after_image, resolved_at, issue_id),
        )
    else:
        conn.execute(
            """UPDATE issues
               SET status = ?, admin_remark = ?, resolved_at = ?
               WHERE issue_id = ?""",
            (new_status, admin_remark, resolved_at, issue_id),
        )
    conn.commit()
    conn.close()

    flash(f"Issue #{issue_id} updated to '{new_status}'.", "success")
    return redirect(url_for("admin_dashboard"))


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(413)
def too_large(e):
    flash("That file is too large. Maximum upload size is 5 MB.", "error")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
