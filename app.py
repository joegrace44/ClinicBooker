# ClinicBooker - INSECURE version (for demonstrating vulnerabilities only)
import sqlite3
from flask import Flask, render_template, request, redirect, session, g

app = Flask(__name__)
app.secret_key = "dev"          # hard-coded secret key
DB = "clinic.db"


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
        # VULNERABILITY: passwords stored in plain text
        con.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")
    con.commit()
    con.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        # VULNERABILITY: password saved in plain text
        db().execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'patient')",
                     (request.form["username"], request.form["password"]))
        db().commit()
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username = ? AND password = ?",
                            (request.form["username"], request.form["password"])).fetchone()
        if user:
            session["user_id"], session["username"], session["role"] = user["id"], user["username"], user["role"]
            return redirect("/")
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
    q = request.args.get("q", "")
    doctors = []
    if q:
        # VULNERABILITY: SQL injection - search term joined straight into the SQL string
        sql = "SELECT * FROM doctors WHERE name LIKE '%" + q + "%' OR specialty LIKE '%" + q + "%'"
        doctors = db().execute(sql).fetchall()
    else:
        doctors = db().execute("SELECT * FROM doctors").fetchall()
    return render_template("index.html", q=q, doctors=doctors)


@app.route("/book", methods=["POST"])
def book():
    if "user_id" not in session:
        return redirect("/login")
    db().execute("INSERT INTO appointments (user_id, doctor_id, reason) VALUES (?, ?, ?)",
                 (session["user_id"], request.form["doctor_id"], request.form["reason"]))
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
    # VULNERABILITY: no ownership check - any logged-in user can open any appointment by ID
    a = db().execute("""SELECT a.id, u.username, d.name AS doctor, a.reason FROM appointments a
                        JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = a.user_id
                        WHERE a.id = ?""", (appt_id,)).fetchone()
    return render_template("appointment.html", a=a)


@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return redirect("/")
    rows = db().execute("""SELECT a.id, u.username, d.name AS doctor, a.reason FROM appointments a
                           JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = a.user_id""").fetchall()
    return render_template("admin.html", appointments=rows)


if __name__ == "__main__":
    init_db()
    # VULNERABILITY: debug mode shows full stack traces to users
    app.run(debug=True)
