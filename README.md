# FixMyCampus 🛠️

A Campus Issue & Maintenance Tracker — students report broken/faulty
things on campus (electrical, plumbing, furniture, Wi-Fi, etc.),
upvote issues that affect them too, and admins track and resolve
them with status updates and "before/after" photos.

Built with **Flask + SQLite + Tailwind CSS + vanilla JavaScript**.
No paid APIs, no heavy frameworks — intentionally simple so a 2-person
student team can read every file and explain it in a viva.

---

## 1. Folder Structure

```
fixmycampus/
├── app.py                 # All Flask routes (auth, dashboard, report, upvote, admin...)
├── database.py             # SQLite connection + table creation (schema lives here)
├── seed.py                  # Populates demo users + 12 sample issues for a quick demo
├── requirements.txt          # Python dependencies
├── fixmycampus.db             # SQLite database file (created automatically, not in git)
├── templates/                  # Jinja2 HTML templates
│   ├── base.html                  # Shared layout: navbar, flash messages, footer
│   ├── login.html                  # Login page
│   ├── register.html                # Registration page
│   ├── dashboard.html                 # Main live feed: stats, search, filters, issue grid
│   ├── report.html                     # "Report a new issue" form
│   ├── issue_detail.html                # Single issue page: photo, status, comments
│   ├── my_issues.html                     # "My Issues" (reported + upvoted)
│   ├── admin.html                          # Admin dashboard: filter + update issues
│   ├── _issue_card.html                     # Reusable issue card (used by 3 pages)
│   └── 404.html                               # Not-found page
└── static/
    ├── js/upvote.js            # Fetch-API upvote toggle (no page reload)
    └── uploads/                # Uploaded before/after photos land here
```

**Who does what, if splitting between two teammates:**
- **Teammate A (Backend):** `app.py`, `database.py`, `seed.py` — routes, auth, SQL queries.
- **Teammate B (Frontend):** everything in `templates/` and `static/` — layout, Tailwind styling, `upvote.js`.

Both should understand the route ↔ template mapping in `app.py` (each `render_template(...)` call names the file it renders) well enough to answer questions in a viva.

---

## 2. Setup Instructions

**Requirements:** Python 3.8+ installed.

```bash
# 1. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with demo users + 12 sample issues
python seed.py

# 4. Run the app
python app.py
```

Then open **http://localhost:5000** in your browser.

Running `python app.py` directly also calls `init_db()` on startup, so
the tables are created automatically even if you skip `seed.py` — but
seeding is strongly recommended so the app looks populated for a demo.

### Demo Login Credentials

`seed.py` prints these to the terminal every time it runs, but for reference:

| Role    | Email                              | Password     |
|---------|-------------------------------------|--------------|
| Admin   | `admin@polaris.edu.in`                | `Campus@123` |
| Student | `shuban.mutagi@polaris.edu.in`          | `Campus@123` |
| Student | `ananya.rao@polaris.edu.in`               | `Campus@123` |
| Student | `rohit.deshpande@polaris.edu.in`            | `Campus@123` |

You can also register a brand-new student account from `/register` —
registration requires a college-style email ending in `.edu`, `.ac.in`,
or `.edu.in`.

---

## 3. Feature Walkthrough (for the viva)

- **Auth:** Passwords are hashed with `werkzeug.security.generate_password_hash`
  — never stored in plain text. `login_required` / `admin_required`
  decorators in `app.py` protect routes.
- **Dashboard (`/dashboard`):** Stats cards (Total/Pending/In Progress/Resolved)
  computed with one SQL aggregate query. Search, Building/Category/Status
  filters, and Newest/Most-Upvoted sorting are all handled server-side
  via query string parameters (`?search=...&building=...&sort=upvoted`).
- **Report Issue (`/report`):** Validates required fields server-side,
  saves the uploaded photo (if any) into `static/uploads/` with a
  unique filename via `werkzeug.utils.secure_filename`, and stores
  only the relative path in SQLite. A small JS snippet calls
  `/api/open-issues?building=...` as soon as a building is picked, to
  warn the student if similar open issues already exist there.
- **Upvoting:** `POST /upvote/<issue_id>` is a JSON endpoint. It
  toggles a row in the `upvotes` table (which has a
  `UNIQUE(issue_id, user_id)` constraint so a user can't double-vote)
  and atomically increments/decrements `issues.upvote_count` in the
  same request. `static/js/upvote.js` calls this with `fetch()` and
  updates the button + count in place — no page reload.
- **Issue Detail (`/issue/<id>`):** Shows before/after photos, status
  badge, admin remark, a simple status timeline, and a comment thread.
- **My Issues (`/my-issues`):** Two sections — issues the logged-in
  student reported, and issues they've upvoted (reported by others).
- **Admin Dashboard (`/admin`):** Filter by status/building and a
  "high priority" toggle (3+ upvotes, still unresolved). Each issue
  has an inline form to change status, add an admin remark, and
  optionally upload an "after fix" photo — handled by
  `POST /admin/issue/<id>/update`.

---

## 4. Database Schema

Four tables, created automatically by `database.py: init_db()`:

- **users** — `user_id, full_name, college_email, register_no, password_hash, role, created_at`
- **issues** — `issue_id, reported_by, title, category, building_name, room_number, description, before_image, after_image, status, admin_remark, upvote_count, created_at, resolved_at`
- **upvotes** — `upvote_id, issue_id, user_id, created_at` with `UNIQUE(issue_id, user_id)`
- **comments** — `comment_id, issue_id, user_id, message, created_at`

No ORM is used on purpose — raw `sqlite3` with named-row access
(`conn.row_factory = sqlite3.Row`) keeps every query visible and easy
to explain line-by-line.

---

## 5. Notes / Known Limitations

- `SECRET_KEY` in `app.py` is a hardcoded dev value — fine for a
  college project/demo, but would need to come from an environment
  variable for any real deployment.
- Uploaded images are capped at 5 MB (`MAX_CONTENT_LENGTH`).
- This is a single-file Flask app (no blueprints) by design, to keep
  it small enough for two people to fully understand.
