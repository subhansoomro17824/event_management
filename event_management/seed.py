"""
seed.py — Populate the database with demo events and a test user.
Run once: python seed.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from app import app, get_db, init_db
from werkzeug.security import generate_password_hash

EVENTS = [
    {
        "title": "Annual Tech Summit 2025",
        "description": "Join the biggest tech conference of the year! Speakers from Google, OpenAI, and more will share the latest in AI, cloud computing, and developer tools. Workshops, networking, and live demos await.",
        "date": "2025-08-15",
        "time": "09:00",
        "location": "Grand Convention Centre, San Francisco",
        "category": "Technology",
        "capacity": 500,
    },
    {
        "title": "Creative Writing Workshop",
        "description": "An intimate workshop for aspiring fiction writers. Explore character development, dialogue, plot structure, and publishing tips with bestselling author Jane Clarke.",
        "date": "2025-09-02",
        "time": "14:00",
        "location": "City Library, Room 4B, Chicago",
        "category": "Arts",
        "capacity": 30,
    },
    {
        "title": "5K Charity Run for Clean Water",
        "description": "Lace up your running shoes for a great cause! All proceeds go toward providing clean drinking water to rural communities. Medals for all finishers. Family-friendly event.",
        "date": "2025-09-20",
        "time": "07:00",
        "location": "Riverside Park, Austin TX",
        "category": "Sports",
        "capacity": 200,
    },
    {
        "title": "Street Food Festival",
        "description": "Sample dishes from 40+ local vendors serving cuisines from around the world. Live music, cooking competitions, and a dedicated kids' zone make this a must-attend weekend event.",
        "date": "2025-10-04",
        "time": "11:00",
        "location": "Downtown Plaza, Miami",
        "category": "Food",
        "capacity": 1000,
    },
    {
        "title": "Python & Flask Bootcamp",
        "description": "A hands-on 1-day intensive covering Flask, SQLAlchemy, REST APIs, and deployment. Bring your laptop. Beginner to intermediate level. Lunch included.",
        "date": "2025-10-18",
        "time": "09:30",
        "location": "Tech Hub, Floor 3, Seattle",
        "category": "Education",
        "capacity": 50,
    },
    {
        "title": "Community Garden Day",
        "description": "Volunteer for a morning of planting, weeding, and building raised beds for the neighbourhood community garden. Gloves and tools provided. All ages welcome!",
        "date": "2025-11-01",
        "time": "08:00",
        "location": "Greenfield Community Garden, Portland",
        "category": "Community",
        "capacity": 60,
    },
]

def seed():
    with app.app_context():
        init_db()
        db = get_db()

        # Create a test attendee account
        if not db.execute("SELECT id FROM users WHERE email='user@demo.com'").fetchone():
            db.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
                ("Demo User", "user@demo.com", generate_password_hash("user123"), "user")
            )
            print("Created attendee: user@demo.com / user123")

        admin = db.execute("SELECT id FROM users WHERE email='admin@demo.com'").fetchone()
        if not admin:
            print("Admin not found — run app first to auto-create it.")
            return

        admin_id = admin["id"]
        existing = db.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]
        if existing:
            print(f"Database already has {existing} events. Skipping seed.")
            db.commit()
            return

        for ev in EVENTS:
            db.execute(
                """INSERT INTO events (title, description, date, time, location, category, capacity, created_by)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (ev["title"], ev["description"], ev["date"], ev["time"],
                 ev["location"], ev["category"], ev["capacity"], admin_id)
            )
            print(f"  + {ev['title']}")

        db.commit()
        print(f"\n✓ Seeded {len(EVENTS)} demo events.")

if __name__ == "__main__":
    seed()
