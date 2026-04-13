from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import date, datetime

app = Flask(__name__)
app.secret_key = "wf_secret_2026"

# ── database ──────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name  TEXT    NOT NULL,
            customer      TEXT,
            site          TEXT,
            planned_start TEXT,
            planned_finish TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id     INTEGER NOT NULL,
            activity       TEXT    NOT NULL,
            owner          TEXT    NOT NULL,
            due_date       TEXT    NOT NULL,
            status         TEXT    NOT NULL DEFAULT 'Not Started',
            remarks        TEXT,
            sequence_order INTEGER NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects (id)
        )
    """)
    conn.commit()
    conn.close()


# ── helpers ───────────────────────────────────────────────────────────────────

SEQUENCE_MAP = {
    "Mechanical": 1,
    "Utilities":  2,
    "Electrical": 3,
    "Test Run":   4,
}

OWNERS = [
    "M. Shatnawi",
    "J. Lohse",
    "Site Engineer",
    "Commissioning Lead",
    "Utilities Engineer",
    "Electrical Engineer",
]

def logged_in():
    return "user" in session


# ── auth ──────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
def login():
    if logged_in():
        return redirect(url_for("projects"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if username == "admin" and password == "admin":
            session["user"] = username
            flash("Welcome back, Admin.", "success")
            return redirect(url_for("projects"))
        flash("Invalid username or password. Please try again.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("login"))


# ── projects ──────────────────────────────────────────────────────────────────

@app.route("/projects", methods=["GET", "POST"])
def projects():
    if not logged_in():
        return redirect(url_for("login"))
    conn = get_db()
    c = conn.cursor()

    if request.method == "POST":
        name   = request.form.get("project_name", "").strip()
        cust   = request.form.get("customer", "").strip()
        site   = request.form.get("site", "").strip()
        start  = request.form.get("planned_start", "").strip()
        finish = request.form.get("planned_finish", "").strip()

        errors = []
        if not name:
            errors.append("Project name is required.")
        if not start or not finish:
            errors.append("Planned start and finish dates are required.")
        else:
            try:
                datetime.strptime(start,  "%Y-%m-%d")
                datetime.strptime(finish, "%Y-%m-%d")
            except ValueError:
                errors.append("Dates must be in YYYY-MM-DD format.")

        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            c.execute(
                "INSERT INTO projects (project_name,customer,site,planned_start,planned_finish) VALUES (?,?,?,?,?)",
                (name, cust, site, start, finish)
            )
            conn.commit()
            flash(f'Project "{name}" created successfully.', "success")

    c.execute("SELECT * FROM projects ORDER BY id DESC")
    all_projects = c.fetchall()
    conn.close()
    return render_template("projects.html", projects=all_projects)


# ── tasks ─────────────────────────────────────────────────────────────────────

@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    if not logged_in():
        return redirect(url_for("login"))
    conn = get_db()
    c = conn.cursor()

    if request.method == "POST":
        project_id = request.form.get("project_id", "").strip()
        activity   = request.form.get("activity", "").strip()
        owner      = request.form.get("owner", "").strip()
        due_date   = request.form.get("due_date", "").strip()
        remarks    = request.form.get("remarks", "").strip()

        errors = []
        if not project_id:
            errors.append("Please select a project.")
        if not activity:
            errors.append("Activity type is required.")
        if not owner:
            errors.append("Owner is required.")
        if not due_date:
            errors.append("Due date is required.")
        else:
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                errors.append("Due date must be YYYY-MM-DD format.")

        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            seq = SEQUENCE_MAP.get(activity, 99)
            c.execute(
                "INSERT INTO tasks (project_id,activity,owner,due_date,status,remarks,sequence_order) VALUES (?,?,?,?,?,?,?)",
                (project_id, activity, owner, due_date, "Not Started", remarks, seq)
            )
            conn.commit()
            flash(f'Task "{activity}" added successfully.', "success")

    c.execute("SELECT * FROM projects ORDER BY project_name")
    all_projects = c.fetchall()

    c.execute("""
        SELECT tasks.*, projects.project_name
        FROM tasks
        INNER JOIN projects ON tasks.project_id = projects.id
        ORDER BY tasks.project_id, tasks.sequence_order, tasks.id
    """)
    all_tasks = c.fetchall()
    conn.close()
    return render_template("tasks.html", tasks=all_tasks, projects=all_projects,
                           owners=OWNERS, activities=list(SEQUENCE_MAP.keys()),
                           today=str(date.today()))


@app.route("/update_task/<int:task_id>", methods=["POST"])
def update_task(task_id):
    if not logged_in():
        return redirect(url_for("login"))

    new_status = request.form.get("status", "").strip()
    valid_statuses = ["Not Started", "In Progress", "Completed"]
    if new_status not in valid_statuses:
        flash("Invalid status value.", "danger")
        return redirect(url_for("tasks"))

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    task = c.fetchone()

    if not task:
        conn.close()
        flash("Task not found.", "danger")
        return redirect(url_for("tasks"))

    # Enforce workflow sequence
    if task["sequence_order"] > 1 and new_status in ["In Progress", "Completed"]:
        prev_seq = task["sequence_order"] - 1
        c.execute(
            "SELECT * FROM tasks WHERE project_id = ? AND sequence_order = ? ORDER BY id ASC LIMIT 1",
            (task["project_id"], prev_seq)
        )
        prev_task = c.fetchone()
        if prev_task and prev_task["status"] != "Completed":
            conn.close()
            flash(
                f'Cannot update "{task["activity"]}": the previous step '
                f'"{prev_task["activity"]}" must be Completed first.',
                "danger"
            )
            return redirect(url_for("tasks"))

    c.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
    conn.commit()
    conn.close()
    flash(f'Task "{task["activity"]}" updated to "{new_status}".', "success")
    return redirect(url_for("tasks"))


# ── dashboard ─────────────────────────────────────────────────────────────────

@app.route("/dashboard")
def dashboard():
    if not logged_in():
        return redirect(url_for("login"))
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM tasks")
    all_tasks = c.fetchall()
    today = str(date.today())

    total      = len(all_tasks)
    completed  = sum(1 for t in all_tasks if t["status"] == "Completed")
    in_prog    = sum(1 for t in all_tasks if t["status"] == "In Progress")
    not_start  = sum(1 for t in all_tasks if t["status"] == "Not Started")
    overdue    = sum(1 for t in all_tasks if t["due_date"] < today and t["status"] != "Completed")
    pct        = round(completed / total * 100) if total else 0

    # Per-project summary
    c.execute("SELECT * FROM projects ORDER BY project_name")
    all_projects = c.fetchall()
    proj_stats = []
    for proj in all_projects:
        c.execute("SELECT * FROM tasks WHERE project_id = ?", (proj["id"],))
        pt = c.fetchall()
        pt_total     = len(pt)
        pt_done      = sum(1 for t in pt if t["status"] == "Completed")
        pt_prog      = sum(1 for t in pt if t["status"] == "In Progress")
        pt_overdue   = sum(1 for t in pt if t["due_date"] < today and t["status"] != "Completed")
        pt_pct       = round(pt_done / pt_total * 100) if pt_total else 0
        proj_stats.append({
            "name":    proj["project_name"],
            "customer": proj["customer"],
            "total":   pt_total,
            "done":    pt_done,
            "prog":    pt_prog,
            "overdue": pt_overdue,
            "pct":     pt_pct,
        })

    conn.close()
    return render_template("dashboard.html",
        total=total, completed=completed, in_prog=in_prog,
        not_start=not_start, overdue=overdue, pct=pct,
        proj_stats=proj_stats
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
