# 🎟️ EventHub — Flask Event Management System

A full-featured event management web application built with Python Flask, SQLite, and Bootstrap 5.

---

## ✨ Features

### Authentication
- User registration & login with **secure password hashing** (Werkzeug PBKDF2)
- Two roles: **Admin (Organizer)** and **User (Attendee)**
- Session-based auth with `login_required` / `admin_required` decorators
- Flash messages on all actions

### Event Management (Admin)
- Create, edit, delete events
- Event fields: title, description, date, time, location, category, capacity, image
- Image upload with preview (PNG/JPG/WEBP, max 5 MB)
- Admin-only access enforced server-side

### Event Browsing
- Responsive grid of event cards with capacity progress bars
- **Search** by title, description, or location
- **Filter** by category and date range
- Pagination-ready structure

### Event Registration
- One-click register / unregister
- Duplicate registration prevention (UNIQUE constraint)
- Capacity enforcement (blocks over-registration)
- Past-event registration blocked

### QR Code Tickets
- Unique QR-style ticket generated per registration
- Displayed on event detail page using Pillow (no external QR lib needed)
- Unique per user+event combination

### Admin Dashboard
- Total events, users, registrations stats
- Per-event attendee count with capacity bar
- Top 5 most popular events
- Recent registrations feed
- Full attendee list per event

---

## 🗂️ Project Structure

```
event_management/
├── app.py              # Main Flask application (routes, auth, DB helpers)
├── qrcode_gen.py       # QR ticket generator using Pillow
├── seed.py             # Demo data seeder
├── requirements.txt    # Python dependencies
├── events.db           # SQLite database (auto-created)
├── static/
│   ├── css/style.css   # Custom design system
│   ├── js/main.js      # Flash auto-dismiss, password toggle, etc.
│   └── uploads/        # Uploaded event images
└── templates/
    ├── base.html        # Navbar, flash messages, footer
    ├── home.html        # Landing page with hero & event grid
    ├── login.html       # Sign-in form
    ├── register.html    # Sign-up form with role selector
    ├── event_list.html  # Browse + search + filter
    ├── event_detail.html# Full event page + QR ticket
    ├── event_form.html  # Create / edit event (admin)
    ├── admin_dashboard.html  # Stats, event table, recent regs
    ├── my_events.html   # User's registered events
    └── error.html       # 403 / 404 / 500 pages
```

---

## 🗄️ Database Schema

```sql
users         (id, name, email, password, role, created_at)
events        (id, title, description, date, time, location,
               category, capacity, image, created_by, created_at)
registrations (id, user_id, event_id, registered_at)
              UNIQUE(user_id, event_id)
```

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install Flask Werkzeug Pillow

# 2. Seed demo data (creates admin@demo.com + 6 sample events)
python seed.py

# 3. Run the development server
python app.py
```

Open http://localhost:5000

### Demo Accounts

| Role    | Email              | Password  |
|---------|--------------------|-----------|
| Admin   | admin@demo.com     | admin123  |
| Attendee| user@demo.com      | user123   |

---

## 🔐 Security Notes

- Passwords are hashed with **PBKDF2-SHA256** via Werkzeug
- CSRF protection is provided by Flask's session signing (secret key)
- File uploads are sanitised with `werkzeug.utils.secure_filename`
- SQL injection prevented via parameterised queries throughout
- Role checks are enforced server-side on every admin route
- **For production:** set `SECRET_KEY` as an environment variable, use HTTPS, and enable `SESSION_COOKIE_SECURE`

---

## ⚙️ Configuration

| Variable            | Default                        | Description                      |
|---------------------|--------------------------------|----------------------------------|
| `SECRET_KEY`        | (insecure dev key)             | Set a long random string in prod |
| `DB_PATH`           | `events.db` (next to app.py)  | SQLite file location             |
| `UPLOAD_DIR`        | `static/uploads/`             | Image storage directory          |
| `MAX_CONTENT_LENGTH`| 5 MB                          | Max upload size                  |

---

## 🛠️ Tech Stack

| Layer     | Technology                          |
|-----------|-------------------------------------|
| Backend   | Python 3.10+ / Flask 3.x            |
| Database  | SQLite 3 via Python's `sqlite3` module |
| Auth      | Werkzeug security (PBKDF2)          |
| Frontend  | Bootstrap 5.3 + Bootstrap Icons     |
| Images    | Pillow (QR tickets + uploads)       |

---

## 📸 Pages Overview

1. **Home** — Hero banner, stats strip, upcoming events grid
2. **Events** — Full searchable/filterable event catalogue
3. **Event Detail** — Full info, registration action, QR ticket
4. **Register / Login** — Clean auth forms with role selection
5. **My Events** — Personal registrations with cancel option
6. **Admin Dashboard** — Stats, management table, popular events
7. **Create / Edit Event** — Form with live image preview

---

*Built with ❤️ using Flask, SQLite, and Bootstrap 5*
