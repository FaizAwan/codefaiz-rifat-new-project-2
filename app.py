import os
import sqlite3
from datetime import date, timedelta
from functools import wraps
from flask import Flask, redirect, render_template_string, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__, static_folder=".", static_url_path="")
app.secret_key = os.environ.get("GYM_SECRET_KEY", "fittrack-python-secret")
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gym.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            plan TEXT NOT NULL,
            fee INTEGER NOT NULL,
            expiry_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            duration_days INTEGER NOT NULL,
            price INTEGER NOT NULL,
            goal TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            date TEXT NOT NULL,
            method TEXT NOT NULL,
            note TEXT
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_name TEXT NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_name TEXT NOT NULL,
            title TEXT NOT NULL,
            schedule TEXT NOT NULL,
            exercises TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_name TEXT NOT NULL,
            due_date TEXT NOT NULL,
            amount INTEGER NOT NULL,
            status TEXT NOT NULL
        );
    """)
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        pw = generate_password_hash("1234")
        cur.executemany(
            "INSERT INTO users (username, password_hash, role, name) VALUES (?, ?, ?, ?)",
            [("owner", pw, "owner", "Alex (Owner)"), ("trainer", pw, "trainer", "Sam (Trainer)"), ("member", pw, "member", "Ali Khan")],
        )
        today = date.today()
        d = lambda n: (today + timedelta(days=n)).isoformat()
        cur.executemany(
            "INSERT INTO members (name, phone, plan, fee, expiry_date) VALUES (?, ?, ?, ?, ?)",
            [("Ali Khan", "0300-1234567", "Gold Monthly", 5000, d(18)), ("Sara Ahmed", "0321-9876543", "Silver Monthly", 3500, d(-3)), ("Usman Tariq", "0333-5551122", "Annual Pro", 45000, d(4))],
        )
        cur.executemany(
            "INSERT INTO plans (name, duration_days, price, goal) VALUES (?, ?, ?, ?)",
            [("Silver Monthly", 30, 3500, "General Fitness & Cardio"), ("Gold Monthly", 30, 5000, "Strength + Group Classes"), ("Annual Pro", 365, 45000, "Full Access + Personal Trainer")],
        )
        cur.executemany(
            "INSERT INTO payments (member_name, amount, date, method, note) VALUES (?, ?, ?, ?, ?)",
            [("Ali Khan", 5000, d(-12), "Cash", "Monthly fee"), ("Sara Ahmed", 3500, d(-33), "Bank Transfer", "Previous month"), ("Usman Tariq", 45000, d(-361), "Card", "Annual renewal due soon")],
        )
        cur.executemany(
            "INSERT INTO attendance (member_name, date, status) VALUES (?, ?, ?)",
            [("Ali Khan", d(0), "Present"), ("Sara Ahmed", d(0), "Absent"), ("Usman Tariq", d(0), "Present")],
        )
        cur.executemany(
            "INSERT INTO workouts (member_name, title, schedule, exercises) VALUES (?, ?, ?, ?)",
            [("Ali Khan", "Upper Body Strength", "Mon / Wed / Fri", "Bench Press 3x10, Pull-ups 3x8"), ("Usman Tariq", "Fat Loss HIIT", "Tue / Thu / Sat", "20m Treadmill, Kettlebell Swings 4x15")],
        )
        cur.executemany(
            "INSERT INTO reminders (member_name, due_date, amount, status) VALUES (?, ?, ?, ?)",
            [("Sara Ahmed", d(-3), 3500, "Overdue"), ("Usman Tariq", d(4), 45000, "Due Soon")],
        )
    conn.commit()
    conn.close()


def expiry_flag(expiry_str):
    diff = (date.fromisoformat(expiry_str) - date.today()).days
    if diff < 0:
        return ("Expired", "badge-danger", True)
    if diff <= 5:
        return (f"Expiring ({diff}d)", "badge-warning", False)
    return ("Active", "badge-success", False)


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            u = session.get("user")
            if not u or u.get("role") not in roles:
                return redirect(url_for("login"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user"] = {"id": user["id"], "username": user["username"], "role": user["role"], "name": user["name"]}
            return redirect(url_for(f"{user['role']}_portal"))
        error = "Invalid username or password."

    return render_template_string("""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>FitTrack Gym - Login</title><link rel="stylesheet" href="/styles.css"></head>
    <body class="login-page"><div class="login-card">
      <h1>FitTrack <span>Gym</span></h1><p class="subtitle">Python + SQLite Portal</p>
      {% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
      <form method="POST">
        <div class="form-group" style="margin-bottom:.9rem;"><label>Username</label><input name="username" required></div>
        <div class="form-group" style="margin-bottom:1.1rem;"><label>Password</label><input type="password" name="password" required></div>
        <button class="btn btn-primary" style="width:100%;">Sign In</button>
      </form>
      <div class="demo-accounts"><strong>Demo (Password: 1234):</strong><br>• owner &nbsp; • trainer &nbsp; • member</div>
      <div style="margin-top:1rem;text-align:center;"><a href="/" style="font-size:.85rem;">&larr; Back to Main Page</a></div>
    </div></body></html>
    """, error=error)


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


@app.route("/owner", methods=["GET", "POST"])
@role_required("owner")
def owner_portal():
    conn = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_member":
            conn.execute("INSERT INTO members (name,phone,plan,fee,expiry_date) VALUES (?,?,?,?,?)",
                         (request.form["name"], request.form["phone"], request.form["plan"], request.form["fee"], request.form["expiry_date"]))
        elif action == "del_member":
            conn.execute("DELETE FROM members WHERE id=?", (request.form["id"],))
        elif action == "add_payment":
            conn.execute("INSERT INTO payments (member_name,amount,date,method,note) VALUES (?,?,?,?,?)",
                         (request.form["member_name"], request.form["amount"], request.form["date"], request.form["method"], request.form.get("note", "")))
        elif action == "del_payment":
            conn.execute("DELETE FROM payments WHERE id=?", (request.form["id"],))
        conn.commit()
        return redirect(url_for("owner_portal"))

    q = request.args.get("q", "").strip().lower()
    members = [dict(r) for r in conn.execute("SELECT * FROM members ORDER BY id DESC").fetchall()]
    for m in members:
        m["flag_label"], m["flag_badge"], m["is_expired"] = expiry_flag(m["expiry_date"])
    if q:
        members = [m for m in members if q in m["name"].lower() or q in m["plan"].lower()]

    payments = [dict(r) for r in conn.execute("SELECT * FROM payments ORDER BY id DESC").fetchall()]
    total_rev = sum(p["amount"] for p in payments)
    expired_count = sum(1 for m in members if m["is_expired"])
    conn.close()

    return render_template_string("""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Owner Portal</title><link rel="stylesheet" href="/styles.css"></head><body>
    <div class="app-shell"><aside class="sidebar"><div class="brand">FitTrack <span>Owner</span></div>
      <div class="sidebar-footer"><a href="/logout" class="btn btn-secondary btn-sm" style="width:100%;">Logout</a></div></aside>
    <main class="main-content">
      <div class="topbar"><h1>Owner Dashboard (Python + SQLite)</h1><div class="user-pill">{{ user.name }}</div></div>
      <div class="stats-grid">
        <div class="stat-card"><div class="label">Members</div><div class="value">{{ members|length }}</div></div>
        <div class="stat-card danger"><div class="label">Expired</div><div class="value">{{ expired_count }}</div></div>
        <div class="stat-card success"><div class="label">Total Revenue</div><div class="value">PKR {{ total_rev }}</div></div>
      </div>
      <div class="card"><div class="card-header"><h2>Add Member</h2></div>
        <form method="POST" class="form-grid"><input type="hidden" name="action" value="add_member">
          <div class="form-group"><label>Name</label><input name="name" required></div>
          <div class="form-group"><label>Phone</label><input name="phone" required></div>
          <div class="form-group"><label>Plan</label><input name="plan" value="Gold Monthly" required></div>
          <div class="form-group"><label>Fee</label><input type="number" name="fee" value="5000" required></div>
          <div class="form-group"><label>Expiry</label><input type="date" name="expiry_date" required></div>
          <div class="form-group" style="justify-content:flex-end;"><button class="btn btn-primary">Add</button></div>
        </form>
      </div>
      <div class="card"><div class="card-header"><h2>Members</h2>
        <form method="GET" style="display:flex;gap:.5rem;"><input name="q" value="{{ q }}" placeholder="Search..."><button class="btn btn-secondary btn-sm">Search</button></form>
      </div><div class="table-wrap"><table><thead><tr><th>Name</th><th>Phone</th><th>Plan</th><th>Fee</th><th>Expiry</th><th>Status</th><th>Action</th></tr></thead><tbody>
        {% for m in members %}<tr class="{{ 'expired-row' if m.is_expired else '' }}">
          <td>{{ m.name }}</td><td>{{ m.phone }}</td><td>{{ m.plan }}</td><td>{{ m.fee }}</td><td>{{ m.expiry_date }}</td>
          <td><span class="badge {{ m.flag_badge }}">{{ m.flag_label }}</span></td>
          <td><form method="POST" style="display:inline;"><input type="hidden" name="action" value="del_member"><input type="hidden" name="id" value="{{ m.id }}"><button class="btn btn-danger btn-sm">Delete</button></form></td>
        </tr>{% endfor %}
      </tbody></table></div></div>
    </main></div></body></html>
    """, user=session["user"], members=members, total_rev=total_rev, expired_count=expired_count, q=q)


@app.route("/trainer")
@role_required("trainer")
def trainer_portal():
    conn = get_db()
    workouts = conn.execute("SELECT * FROM workouts ORDER BY id DESC").fetchall()
    attendance = conn.execute("SELECT * FROM attendance ORDER BY id DESC").fetchall()
    conn.close()
    return render_template_string("""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Trainer Portal</title><link rel="stylesheet" href="/styles.css"></head><body>
    <div class="app-shell"><aside class="sidebar"><div class="brand">FitTrack <span>Trainer</span></div>
      <div class="sidebar-footer"><a href="/logout" class="btn btn-secondary btn-sm" style="width:100%;">Logout</a></div></aside>
    <main class="main-content"><div class="topbar"><h1>Trainer Portal</h1><div class="user-pill">{{ user.name }}</div></div>
      <div class="card"><div class="card-header"><h2>Workout Plans</h2></div><div class="table-wrap"><table><thead><tr><th>Member</th><th>Title</th><th>Schedule</th><th>Exercises</th></tr></thead><tbody>
        {% for w in workouts %}<tr><td>{{ w.member_name }}</td><td>{{ w.title }}</td><td>{{ w.schedule }}</td><td>{{ w.exercises }}</td></tr>{% endfor %}
      </tbody></table></div></div>
      <div class="card"><div class="card-header"><h2>Attendance</h2></div><div class="table-wrap"><table><thead><tr><th>Member</th><th>Date</th><th>Status</th></tr></thead><tbody>
        {% for a in attendance %}<tr><td>{{ a.member_name }}</td><td>{{ a.date }}</td><td>{{ a.status }}</td></tr>{% endfor %}
      </tbody></table></div></div>
    </main></div></body></html>
    """, user=session["user"], workouts=workouts, attendance=attendance)


@app.route("/member")
@role_required("member")
def member_portal():
    conn = get_db()
    name = session["user"]["name"]
    me = conn.execute("SELECT * FROM members WHERE name = ?", (name,)).fetchone()
    workouts = conn.execute("SELECT * FROM workouts WHERE member_name = ? ORDER BY id DESC", (name,)).fetchall()
    payments = conn.execute("SELECT * FROM payments WHERE member_name = ? ORDER BY id DESC", (name,)).fetchall()
    conn.close()
    return render_template_string("""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Member Portal</title><link rel="stylesheet" href="/styles.css"></head><body>
    <div class="app-shell"><aside class="sidebar"><div class="brand">FitTrack <span>Member</span></div>
      <div class="sidebar-footer"><a href="/logout" class="btn btn-secondary btn-sm" style="width:100%;">Logout</a></div></aside>
    <main class="main-content"><div class="topbar"><h1>Member Portal</h1><div class="user-pill">{{ user.name }}</div></div>
      {% if me %}<div class="stats-grid">
        <div class="stat-card"><div class="label">Plan</div><div class="value">{{ me.plan }}</div></div>
        <div class="stat-card"><div class="label">Expiry</div><div class="value">{{ me.expiry_date }}</div></div>
      </div>{% endif %}
      <div class="card"><div class="card-header"><h2>My Workouts</h2></div><div class="table-wrap"><table><thead><tr><th>Title</th><th>Schedule</th><th>Exercises</th></tr></thead><tbody>
        {% for w in workouts %}<tr><td>{{ w.title }}</td><td>{{ w.schedule }}</td><td>{{ w.exercises }}</td></tr>{% endfor %}
      </tbody></table></div></div>
      <div class="card"><div class="card-header"><h2>My Payments</h2></div><div class="table-wrap"><table><thead><tr><th>Amount</th><th>Date</th><th>Method</th></tr></thead><tbody>
        {% for p in payments %}<tr><td>PKR {{ p.amount }}</td><td>{{ p.date }}</td><td>{{ p.method }}</td></tr>{% endfor %}
      </tbody></table></div></div>
    </main></div></body></html>
    """, user=session["user"], me=me, workouts=workouts, payments=payments)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
