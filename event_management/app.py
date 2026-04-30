"""
Event Management System - Main Application
==========================================
Full-stack Flask app with user auth, event CRUD, registrations,
admin dashboard, QR codes, and search/filter functionality.
"""

import os
import io
import base64
import sqlite3
import qrcode_gen  # our local QR generator (no external lib needed)
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# ─── App Configuration ────────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production-xyz123")

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DB_PATH    = os.path.join(BASE_DIR, "events.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ─── Database Helpers ─────────────────────────────────────────────────────────

def get_db():
    """Open a per-request SQLite connection stored on Flask's g object."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row   # rows behave like dicts
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    """Create tables if they don't already exist."""
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            role        TEXT    NOT NULL DEFAULT 'user',  -- 'admin' | 'user'
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS events (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            title         TEXT    NOT NULL,
            description   TEXT,
            date          TEXT    NOT NULL,   -- YYYY-MM-DD
            time          TEXT    NOT NULL,   -- HH:MM
            location      TEXT    NOT NULL,
            category      TEXT    DEFAULT 'General',
            capacity      INTEGER DEFAULT 100,
            image         TEXT    DEFAULT '',
            created_by    INTEGER NOT NULL REFERENCES users(id),
            created_at    TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS registrations (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL REFERENCES users(id)  ON DELETE CASCADE,
            event_id     INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            registered_at TEXT   DEFAULT (datetime('now')),
            UNIQUE(user_id, event_id)
        );
    """)
    db.commit()

    # Seed a default admin account (email: admin@demo.com / password: admin123)
    admin = db.execute("SELECT id FROM users WHERE email='admin@demo.com'").fetchone()
    if not admin:
        db.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
            ("Admin", "admin@demo.com", generate_password_hash("admin123"), "admin")
        )
        db.commit()

# ─── Auth Decorators ──────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            abort(403)
        return f(*args, **kwargs)
    return decorated

# ─── Template Context Processor ───────────────────────────────────────────────

@app.context_processor
def inject_user():
    """Make current user info available in every template."""
    return {
        "current_user_id":   session.get("user_id"),
        "current_user_name": session.get("user_name"),
        "current_user_role": session.get("role"),
        "is_admin":          session.get("role") == "admin",
        "today":             datetime.now().strftime("%Y-%m-%d"),
        "today_str":         datetime.now().strftime("%Y-%m-%d"),
    }

# ─── Utility Functions ────────────────────────────────────────────────────────

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

def save_image(file_obj):
    """Save uploaded image; return the relative path for DB storage."""
    if not file_obj or file_obj.filename == "":
        return ""
    if not allowed_file(file_obj.filename):
        return ""
    filename = secure_filename(file_obj.filename)
    # Prefix with timestamp to avoid collisions
    unique_name = f"{int(datetime.now().timestamp())}_{filename}"
    file_obj.save(os.path.join(UPLOAD_DIR, unique_name))
    return unique_name   # stored relative to static/uploads/

def validate_form(**fields):
    """Return list of error messages for empty required fields."""
    errors = []
    for label, value in fields.items():
        if not value or not str(value).strip():
            errors.append(f"{label} is required.")
    return errors

# ─── Authentication Routes ────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")
        role     = request.form.get("role", "user")

        # Basic validation
        errors = validate_form(Name=name, Email=email, Password=password)
        if password != confirm:
            errors.append("Passwords do not match.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if role not in ("admin", "user"):
            role = "user"

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html", form=request.form)

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if existing:
            flash("An account with that email already exists.", "danger")
            return render_template("register.html", form=request.form)

        hashed = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
            (name, email, hashed, role)
        )
        db.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db   = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"]   = user["id"]
            session["user_name"] = user["name"]
            session["role"]      = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            next_url = request.args.get("next")
            return redirect(next_url if next_url else url_for("home"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

# ─── Public Routes ────────────────────────────────────────────────────────────

@app.route("/")
def home():
    db = get_db()
    # Upcoming events (today onwards), most recent first
    events = db.execute("""
        SELECT e.*, u.name AS organizer,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS attendee_count
        FROM events e
        JOIN users u ON u.id = e.created_by
        WHERE e.date >= date('now')
        ORDER BY e.date ASC, e.time ASC
        LIMIT 6
    """).fetchall()
    return render_template("home.html", events=events)


@app.route("/events")
def event_list():
    db = get_db()
    search   = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    date_from = request.args.get("from", "").strip()
    date_to   = request.args.get("to", "").strip()

    query  = """
        SELECT e.*, u.name AS organizer,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS attendee_count
        FROM events e
        JOIN users u ON u.id = e.created_by
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (e.title LIKE ? OR e.description LIKE ? OR e.location LIKE ?)"
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if category:
        query += " AND e.category = ?"
        params.append(category)
    if date_from:
        query += " AND e.date >= ?"
        params.append(date_from)
    if date_to:
        query += " AND e.date <= ?"
        params.append(date_to)

    query += " ORDER BY e.date ASC, e.time ASC"

    events = db.execute(query, params).fetchall()

    # All categories for filter dropdown
    cats = db.execute("SELECT DISTINCT category FROM events ORDER BY category").fetchall()
    categories = [c["category"] for c in cats]

    # Which events has the current user registered for?
    registered_ids = set()
    if "user_id" in session:
        rows = db.execute(
            "SELECT event_id FROM registrations WHERE user_id=?", (session["user_id"],)
        ).fetchall()
        registered_ids = {r["event_id"] for r in rows}

    return render_template(
        "event_list.html",
        events=events,
        categories=categories,
        registered_ids=registered_ids,
        filters={"q": search, "category": category, "from": date_from, "to": date_to},
    )


@app.route("/events/<int:event_id>")
def event_detail(event_id):
    db = get_db()
    event = db.execute("""
        SELECT e.*, u.name AS organizer,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS attendee_count
        FROM events e
        JOIN users u ON u.id = e.created_by
        WHERE e.id = ?
    """, (event_id,)).fetchone()

    if not event:
        abort(404)

    is_registered = False
    qr_data_uri   = ""

    if "user_id" in session:
        reg = db.execute(
            "SELECT id FROM registrations WHERE user_id=? AND event_id=?",
            (session["user_id"], event_id)
        ).fetchone()
        is_registered = reg is not None

        if is_registered:
            # Generate QR code as a base64 data-URI (no file needed)
            qr_data_uri = qrcode_gen.make_qr_data_uri(
                f"EVENT:{event_id}|USER:{session['user_id']}|{event['title']}"
            )

    # Attendees list (admin sees full list, others see count only)
    attendees = []
    if session.get("role") == "admin":
        attendees = db.execute("""
            SELECT u.name, u.email, r.registered_at
            FROM registrations r
            JOIN users u ON u.id = r.user_id
            WHERE r.event_id = ?
            ORDER BY r.registered_at ASC
        """, (event_id,)).fetchall()

    return render_template(
        "event_detail.html",
        event=event,
        is_registered=is_registered,
        attendees=attendees,
        qr_data_uri=qr_data_uri,
    )

# ─── Registration Routes ──────────────────────────────────────────────────────

@app.route("/events/<int:event_id>/register", methods=["POST"])
@login_required
def register_event(event_id):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not event:
        abort(404)

    # Check capacity
    count = db.execute(
        "SELECT COUNT(*) AS cnt FROM registrations WHERE event_id=?", (event_id,)
    ).fetchone()["cnt"]
    if count >= event["capacity"]:
        flash("Sorry, this event is fully booked.", "warning")
        return redirect(url_for("event_detail", event_id=event_id))

    # Check event hasn't passed
    event_dt = datetime.strptime(f"{event['date']} {event['time']}", "%Y-%m-%d %H:%M")
    if event_dt < datetime.now():
        flash("This event has already passed.", "warning")
        return redirect(url_for("event_detail", event_id=event_id))

    try:
        db.execute(
            "INSERT INTO registrations (user_id, event_id) VALUES (?,?)",
            (session["user_id"], event_id)
        )
        db.commit()
        flash("You're registered! Check your ticket below.", "success")
    except sqlite3.IntegrityError:
        flash("You are already registered for this event.", "info")

    return redirect(url_for("event_detail", event_id=event_id))


@app.route("/events/<int:event_id>/unregister", methods=["POST"])
@login_required
def unregister_event(event_id):
    db = get_db()
    db.execute(
        "DELETE FROM registrations WHERE user_id=? AND event_id=?",
        (session["user_id"], event_id)
    )
    db.commit()
    flash("You have been unregistered from this event.", "info")
    return redirect(url_for("event_detail", event_id=event_id))

# ─── User Profile & My Events ─────────────────────────────────────────────────

@app.route("/my-events")
@login_required
def my_events():
    db = get_db()
    events = db.execute("""
        SELECT e.*, r.registered_at,
               (SELECT COUNT(*) FROM registrations rx WHERE rx.event_id = e.id) AS attendee_count
        FROM registrations r
        JOIN events e ON e.id = r.event_id
        WHERE r.user_id = ?
        ORDER BY e.date ASC
    """, (session["user_id"],)).fetchall()
    return render_template("my_events.html", events=events)

# ─── Admin Routes ─────────────────────────────────────────────────────────────

@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()

    total_events = db.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]
    total_users  = db.execute("SELECT COUNT(*) AS c FROM users WHERE role='user'").fetchone()["c"]
    total_regs   = db.execute("SELECT COUNT(*) AS c FROM registrations").fetchone()["c"]

    # Events with attendee counts
    events = db.execute("""
        SELECT e.*,
               (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS attendee_count
        FROM events e
        ORDER BY e.date DESC
    """).fetchall()

    # Top 5 most popular events
    popular = db.execute("""
        SELECT e.title, COUNT(r.id) AS cnt
        FROM events e
        LEFT JOIN registrations r ON r.event_id = e.id
        GROUP BY e.id
        ORDER BY cnt DESC
        LIMIT 5
    """).fetchall()

    # Recent registrations
    recent_regs = db.execute("""
        SELECT u.name, u.email, e.title, r.registered_at
        FROM registrations r
        JOIN users u ON u.id = r.user_id
        JOIN events e ON e.id = r.event_id
        ORDER BY r.registered_at DESC
        LIMIT 10
    """).fetchall()

    return render_template(
        "admin_dashboard.html",
        total_events=total_events,
        total_users=total_users,
        total_regs=total_regs,
        events=events,
        popular=popular,
        recent_regs=recent_regs,
    )


@app.route("/admin/events/new", methods=["GET", "POST"])
@admin_required
def create_event():
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        date        = request.form.get("date", "").strip()
        time_       = request.form.get("time", "").strip()
        location    = request.form.get("location", "").strip()
        category    = request.form.get("category", "General").strip()
        capacity    = request.form.get("capacity", "100").strip()
        image_file  = request.files.get("image")

        errors = validate_form(Title=title, Date=date, Time=time_, Location=location)
        try:
            capacity = int(capacity)
            if capacity < 1:
                errors.append("Capacity must be at least 1.")
        except ValueError:
            errors.append("Capacity must be a whole number.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("event_form.html", form=request.form, action="create")

        image_name = save_image(image_file)

        db = get_db()
        db.execute(
            """INSERT INTO events (title, description, date, time, location, category,
                                   capacity, image, created_by)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (title, description, date, time_, location, category,
             capacity, image_name, session["user_id"])
        )
        db.commit()
        flash(f'Event "{title}" created successfully!', "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("event_form.html", form={}, action="create")


@app.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_event(event_id):
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not event:
        abort(404)

    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        date        = request.form.get("date", "").strip()
        time_       = request.form.get("time", "").strip()
        location    = request.form.get("location", "").strip()
        category    = request.form.get("category", "General").strip()
        capacity    = request.form.get("capacity", "100").strip()
        image_file  = request.files.get("image")

        errors = validate_form(Title=title, Date=date, Time=time_, Location=location)
        try:
            capacity = int(capacity)
        except ValueError:
            errors.append("Capacity must be a whole number.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("event_form.html", form=request.form, event=event, action="edit")

        # Only update image if a new one is uploaded
        image_name = event["image"]
        if image_file and image_file.filename:
            image_name = save_image(image_file) or image_name

        db.execute(
            """UPDATE events SET title=?, description=?, date=?, time=?, location=?,
                                  category=?, capacity=?, image=?
               WHERE id=?""",
            (title, description, date, time_, location, category, capacity, image_name, event_id)
        )
        db.commit()
        flash(f'Event "{title}" updated.', "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("event_form.html", form=event, event=event, action="edit")


@app.route("/admin/events/<int:event_id>/delete", methods=["POST"])
@admin_required
def delete_event(event_id):
    db = get_db()
    event = db.execute("SELECT title FROM events WHERE id=?", (event_id,)).fetchone()
    if not event:
        abort(404)
    db.execute("DELETE FROM events WHERE id=?", (event_id,))
    db.commit()
    flash(f'Event "{event["title"]}" deleted.', "success")
    return redirect(url_for("admin_dashboard"))

# ─── Error Handlers ───────────────────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, message="Access Forbidden"), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="Page Not Found"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Internal Server Error"), 500

# ─── Startup ──────────────────────────────────────────────────────────────────

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
