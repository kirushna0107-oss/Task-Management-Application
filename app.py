
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "task_management_secret"

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    # Add priority to existing databases without deleting tasks
    columns = [row["name"] for row in conn.execute(
        "PRAGMA table_info(tasks)"
    ).fetchall()]

    if "priority" not in columns:
        conn.execute("""
            ALTER TABLE tasks
            ADD COLUMN priority TEXT DEFAULT 'Medium'
        """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "All")

    conn = get_db()

    query = "SELECT * FROM tasks WHERE user_id = ?"
    params = [session["user_id"]]

    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if status_filter in ["Pending", "Completed"]:
        query += " AND status = ?"
        params.append(status_filter)

    query += " ORDER BY id DESC"

    tasks = conn.execute(query, params).fetchall()

    all_tasks = conn.execute(
        "SELECT * FROM tasks WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "index.html",
        tasks=tasks,
        all_tasks=all_tasks,
        search=search,
        status_filter=status_filter
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            conn.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists!")
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))

        flash("Invalid username or password!")

    return render_template("login.html")


@app.route("/add", methods=["POST"])
def add_task():
    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form["title"].strip()
    description = request.form["description"]
    priority = request.form.get("priority", "Medium")

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    if title:
        conn = get_db()
        conn.execute("""
            INSERT INTO tasks (user_id, title, description, priority)
            VALUES (?, ?, ?, ?)
        """, (session["user_id"], title, description, priority))
        conn.commit()
        conn.close()

    return redirect(url_for("home"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    task = conn.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"])
    ).fetchone()

    if task is None:
        conn.close()
        return redirect(url_for("home"))

    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"]
        priority = request.form.get("priority", "Medium")

        if priority not in ["High", "Medium", "Low"]:
            priority = "Medium"

        if title:
            conn.execute("""
                UPDATE tasks
                SET title = ?, description = ?, priority = ?
                WHERE id = ? AND user_id = ?
            """, (
                title, description, priority,
                task_id, session["user_id"]
            ))
            conn.commit()

        conn.close()
        return redirect(url_for("home"))

    conn.close()
    return render_template("edit.html", task=task)


@app.route("/complete/<int:task_id>")
def complete_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute("""
        UPDATE tasks SET status = 'Completed'
        WHERE id = ? AND user_id = ?
    """, (task_id, session["user_id"]))
    conn.commit()
    conn.close()

    return redirect(url_for("home"))


@app.route("/delete/<int:task_id>")
def delete_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"])
    )
    conn.commit()
    conn.close()

    return redirect(url_for("home"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)
