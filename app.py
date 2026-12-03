# ClinicBooker - SECURE version
import logging
import re
import os
import sqlite3
from flask import Flask, render_template, request, redirect, session, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# FIX: secret key from an environment variable, random if not set
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
DB = "clinic.db"

# FIX: security events written to a log file
logging.basicConfig(filename="security.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("security")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(e):
    if "db" in g:
        g.db.close()


def init_db():
    con = sqlite3.connect(DB)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT);
        CREATE TABLE IF NOT EXISTS doctors (id INTEGER PRIMARY KEY, name TEXT, specialty TEXT);
        CREATE TABLE IF NOT EXISTS appointments (id INTEGER PRIMARY KEY, user_id INTEGER, doctor_id INTEGER, reason TEXT);
    """)
    if not con.execute("SELECT 1 FROM doctors").fetchone():
        con.executemany("INSERT INTO doctors (name, specialty) VALUES (?, ?)",
                        [("Dr Mary Byrne", "GP"), ("Dr John Walsh", "Dermatology"), ("Dr Aoife Kelly", "Physiotherapy")])
        # FIX: passwords stored as salted hashes
        con.execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'admin')",
                    ("admin", generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123"))))
    con.commit()
    con.close()


# FIX: Content Security Policy blocks inline scripts, so injected <script> tags will not run
@app.after_request
def security_headers(resp):
    resp.headers["Content-Security-Policy"] = "default-src 'self'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# FIX: generic error pages instead of stack traces
@app.errorhandler(404)
def not_found(e):
    return "Page not found", 404


@app.errorhandler(500)
def server_error(e):
    log.error("Server error on %s", request.path)
    return "Something went wrong", 500


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username, password = request.form["username"].strip(), request.form["password"]
        # FIX: basic input validation
        if not (3 <= len(username) <= 30 and username.isalnum()) or len(password) < 8:
            log.warning("Rejected registration input from %s", request.remote_addr)
            return render_template("register.html", error="Username 3-30 letters/numbers, password 8+ characters")
        try:
            db().execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'patient')",
                         (username, generate_password_hash(password)))
            db().commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Username already taken")
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username = ?", (request.form["username"],)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session["user_id"], session["username"], session["role"] = user["id"], user["username"], user["role"]
            log.info("Login success user_id=%s", user["id"])
            return redirect("/")
        # FIX: failed logins logged (username repr'd so newlines can't fake log lines)
        log.warning("Failed login for username=%r from %s", request.form["username"], request.remote_addr)
        error = "Wrong username or password"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")
    q = request.args.get("q", "").strip()
    # FIX: allow-list validation - letters, numbers, spaces, ' - . only, max 50 characters.
    # Rejected input is logged (the input itself is not, so it can't fake log lines).
    if not re.fullmatch(r"[A-Za-z0-9 '.\-]{0,50}", q):
        log.warning("Rejected search input from user_id=%s", session["user_id"])
        return render_template("index.html", q="", doctors=[], error="Invalid search")
    if q:
        # FIX: parameterised query - the search term is data, never part of the SQL
        doctors = db().execute("SELECT * FROM doctors WHERE name LIKE ? OR specialty LIKE ?",
                               ("%" + q + "%", "%" + q + "%")).fetchall()
    else:
        doctors = db().execute("SELECT * FROM doctors").fetchall()
    return render_template("index.html", q=q, doctors=doctors)


@app.route("/book", methods=["POST"])
def book():
    if "user_id" not in session:
        return redirect("/login")
    reason = request.form["reason"].strip()[:200]   # FIX: limit input length
    if not db().execute("SELECT 1 FROM doctors WHERE id = ?", (request.form["doctor_id"],)).fetchone():
        abort(404)
    db().execute("INSERT INTO appointments (user_id, doctor_id, reason) VALUES (?, ?, ?)",
                 (session["user_id"], request.form["doctor_id"], reason))
    db().commit()
    return redirect("/appointments")


@app.route("/appointments")
def appointments():
    if "user_id" not in session:
        return redirect("/login")
    rows = db().execute("""SELECT a.id, d.name AS doctor, a.reason FROM appointments a
                           JOIN doctors d ON d.id = a.doctor_id WHERE a.user_id = ?""",
                        (session["user_id"],)).fetchall()
    return render_template("appointments.html", appointments=rows)


@app.route("/appointment/<int:appt_id>")
def appointment(appt_id):
    if "user_id" not in session:
        return redirect("/login")
    # FIX: ownership check - only the patient who booked it (or an admin) can view it
    a = db().execute("""SELECT a.id, a.user_id, u.username, d.name AS doctor, a.reason FROM appointments a
                        JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = a.user_id
                        WHERE a.id = ?""", (appt_id,)).fetchone()
    if a is None or (a["user_id"] != session["user_id"] and session.get("role") != "admin"):
        log.warning("Denied access to appointment %s for user_id=%s", appt_id, session["user_id"])
        abort(404)   # same response whether it doesn't exist or isn't yours
    return render_template("appointment.html", a=a)


@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        log.warning("Non-admin user_id=%s tried to open /admin", session.get("user_id"))
        abort(404)
    rows = db().execute("""SELECT a.id, u.username, d.name AS doctor, a.reason FROM appointments a
                           JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = a.user_id""").fetchall()
    return render_template("admin.html", appointments=rows)


if __name__ == "__main__":
    init_db()
    app.run(debug=False)   # FIX: debug mode off
