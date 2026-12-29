import os
import re
import secrets
from functools import wraps
from getpass import getpass

import mysql.connector
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

DB = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
)
CATEGORIES = ["Academic", "Hostel", "Library", "Transport", "Infrastructure", "Other"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Pending", "In Progress", "Resolved", "Rejected"]


# ---------- database ----------
def db():
    if "db" not in g:
        g.db = mysql.connector.connect(database="complaint_db", **DB)
    return g.db


def query(sql, args=()):
    cur = db().cursor(dictionary=True, buffered=True)
    cur.execute(sql, args)
    return cur.fetchall() if cur.with_rows else cur.lastrowid


@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn:
        conn.close()


@app.cli.command("init-db")
def init_db():
    conn = mysql.connector.connect(**DB)
    cur = conn.cursor()
    with open(os.path.join(app.root_path, "schema.sql"), encoding="utf-8") as f:
        for statement in f.read().split(";"):
            if statement.strip():
                cur.execute(statement)
    conn.commit()
    conn.close()
    print("Database ready.")


@app.cli.command("create-admin")
def create_admin():
    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass("Password (min 8 characters): ")
    if not name or not email or len(password) < 8:
        print("Name, email and a password of 8+ characters are required.")
        return
    try:
        query("INSERT INTO users (name, email, password_hash, role) VALUES (%s,%s,%s,'admin')",
              (name, email, generate_password_hash(password)))
        db().commit()
        print("Admin created.")
    except mysql.connector.IntegrityError:
        print("That email is already registered.")


# ---------- security ----------
@app.before_request
def csrf_protect():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400)


def login_required(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


@app.template_filter("ticket")
def ticket(number):
    return f"CMP-{number:04d}"


# ---------- registration and login ----------
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("admin" if session["role"] == "admin" else "dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in ("name", "email", "roll_no", "department")}
        password = request.form.get("password", "")
        if not all(f.values()) or len(password) < 8:
            flash("Fill in every field and use a password of at least 8 characters.")
        else:
            try:
                query("INSERT INTO users (name, email, roll_no, department, password_hash) "
                      "VALUES (%s,%s,%s,%s,%s)",
                      (f["name"], f["email"].lower(), f["roll_no"], f["department"],
                       generate_password_hash(password)))
                db().commit()
                flash("Account created. You can now log in.")
                return redirect(url_for("login"))
            except mysql.connector.IntegrityError:
                flash("That email or roll number is already registered.")
    return render_template("auth.html", register=True)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        rows = query("SELECT * FROM users WHERE email=%s",
                     (request.form.get("email", "").strip().lower(),))
        if rows and check_password_hash(rows[0]["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(user_id=rows[0]["id"], name=rows[0]["name"], role=rows[0]["role"])
            return redirect(url_for("home"))
        flash("Email or password is incorrect.")
    return render_template("auth.html", register=False)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- submission and tracking ----------
@app.route("/dashboard")
@login_required("student")
def dashboard():
    rows = query("SELECT * FROM complaints WHERE user_id=%s ORDER BY id DESC", (session["user_id"],))
    return render_template("dashboard.html", complaints=rows)


@app.route("/complaints/new", methods=["GET", "POST"])
@login_required("student")
def new_complaint():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category")
        priority = request.form.get("priority")
        if (not title or len(title) > 150 or not description
                or category not in CATEGORIES or priority not in PRIORITIES):
            flash("Add a title, category, priority and description.")
        else:
            cid = query("INSERT INTO complaints (user_id, title, category, priority, description) "
                        "VALUES (%s,%s,%s,%s,%s)",
                        (session["user_id"], title, category, priority, description))
            query("INSERT INTO complaint_updates (complaint_id, status, remark) VALUES (%s,'Pending',%s)",
                  (cid, "Complaint submitted."))
            db().commit()
            flash(f"Complaint submitted. Your ticket number is {ticket(cid)}.")
            return redirect(url_for("complaint", cid=cid))
    return render_template("new.html", categories=CATEGORIES, priorities=PRIORITIES)


@app.route("/track")
@login_required()
def track():
    digits = re.sub(r"\D", "", request.args.get("ticket", ""))
    if digits:
        return redirect(url_for("complaint", cid=int(digits)))
    flash("Enter a ticket number, for example CMP-0001.")
    return redirect(url_for("home"))


@app.route("/complaints/<int:cid>")
@login_required()
def complaint(cid):
    rows = query("SELECT c.*, u.name, u.roll_no, u.department FROM complaints c "
                 "JOIN users u ON u.id=c.user_id WHERE c.id=%s", (cid,))
    if not rows or (session["role"] != "admin" and rows[0]["user_id"] != session["user_id"]):
        abort(404)
    updates = query("SELECT * FROM complaint_updates WHERE complaint_id=%s ORDER BY id", (cid,))
    return render_template("detail.html", c=rows[0], updates=updates, statuses=STATUSES)


# ---------- admin dashboard and resolution ----------
@app.route("/admin")
@login_required("admin")
def admin():
    status = request.args.get("status", "")
    sql = "SELECT c.*, u.name FROM complaints c JOIN users u ON u.id=c.user_id"
    args = ()
    if status in STATUSES:
        sql, args = sql + " WHERE c.status=%s", (status,)
    rows = query(sql + " ORDER BY c.id DESC", args)
    counts = {s: 0 for s in STATUSES}
    for r in query("SELECT status, COUNT(*) AS n FROM complaints GROUP BY status"):
        counts[r["status"]] = r["n"]
    return render_template("admin.html", complaints=rows, counts=counts, selected=status)


@app.route("/complaints/<int:cid>/update", methods=["POST"])
@login_required("admin")
def update_complaint(cid):
    status = request.form.get("status")
    remark = request.form.get("remark", "").strip()
    if not query("SELECT id FROM complaints WHERE id=%s", (cid,)):
        abort(404)
    if status not in STATUSES:
        abort(400)
    if status in ("Resolved", "Rejected") and not remark:
        flash("Add a remark explaining the decision before closing a complaint.")
    else:
        query("UPDATE complaints SET status=%s WHERE id=%s", (status, cid))
        query("INSERT INTO complaint_updates (complaint_id, status, remark) VALUES (%s,%s,%s)",
              (cid, status, remark))
        db().commit()
        flash("Complaint updated.")
    return redirect(url_for("complaint", cid=cid))


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
