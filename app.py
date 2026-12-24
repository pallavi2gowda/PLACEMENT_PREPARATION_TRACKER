from datetime import datetime, timezone
from functools import wraps
import csv
import os
import re
import secrets
import tempfile
import threading
import uuid

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Create data folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(BASE_DIR, "data")
app.config["DATA_DIR"] = DATA_DIR
os.makedirs(DATA_DIR, exist_ok=True)

# CSV file names and schemas
USERS_FILENAME = "users.csv"
TOPICS_FILENAME = "topics.csv"
MOCK_FILENAME = "mock_tests.csv"
APPLICATIONS_FILENAME = "applications.csv"

LEGACY_USER_ID = "legacy"

CSV_SCHEMAS = {
    USERS_FILENAME: [
        "user_id",
        "full_name",
        "email",
        "password_hash",
        "created_at",
    ],
    TOPICS_FILENAME: ["user_id", "topic", "category", "status"],
    MOCK_FILENAME: [
        "user_id",
        "test_name",
        "total_marks",
        "obtained_marks",
        "percentage",
    ],
    APPLICATIONS_FILENAME: [
        "user_id",
        "company_name",
        "job_role",
        "application_date",
        "status",
    ],
}

# Default CSV file paths
USERS_FILE = os.path.join(DATA_DIR, USERS_FILENAME)
TOPICS_FILE = os.path.join(DATA_DIR, TOPICS_FILENAME)
MOCK_FILE = os.path.join(DATA_DIR, MOCK_FILENAME)
APPLICATIONS_FILE = os.path.join(DATA_DIR, APPLICATIONS_FILENAME)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CSV_LOCK = threading.Lock()


def get_data_dir():
    data_dir = app.config["DATA_DIR"]
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_csv_path(filename):
    return os.path.join(get_data_dir(), filename)


def _atomic_write_csv(file_path, fieldnames, rows):
    directory = os.path.dirname(file_path)
    fd, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as temp_file:
            writer = csv.DictWriter(temp_file, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        os.replace(temp_path, file_path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def create_csv_files():
    """Create missing CSV files and migrate legacy CSVs to include user_id."""
    with CSV_LOCK:
        for filename, headings in CSV_SCHEMAS.items():
            file_path = get_csv_path(filename)
            if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
                _atomic_write_csv(file_path, headings, [])
                continue

            with open(file_path, "r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                existing_headers = reader.fieldnames or []
                if "user_id" in existing_headers:
                    continue
                existing_rows = list(reader)

            migrated_rows = []
            for row in existing_rows:
                if not any((value or "").strip() for value in row.values()):
                    continue
                migrated_row = {field: row.get(field, "") for field in headings}
                migrated_row["user_id"] = LEGACY_USER_ID
                migrated_rows.append(migrated_row)

            _atomic_write_csv(file_path, headings, migrated_rows)


def read_csv_rows(filename):
    file_path = get_csv_path(filename)
    with CSV_LOCK:
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            return []
        with open(file_path, "r", newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))


def append_csv_row(filename, row):
    file_path = get_csv_path(filename)
    fieldnames = CSV_SCHEMAS[filename]
    with CSV_LOCK:
        file_exists = os.path.exists(file_path) and os.path.getsize(file_path) > 0
        with open(file_path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def get_user_records(filename, user_id):
    return [
        row for row in read_csv_rows(filename)
        if row.get("user_id") == user_id
    ]


def find_user_by_email(email):
    normalized = email.strip().lower()
    for user in read_csv_rows(USERS_FILENAME):
        if (user.get("email") or "").strip().lower() == normalized:
            return user
    return None


def find_user_by_id(user_id):
    if not user_id:
        return None
    for user in read_csv_rows(USERS_FILENAME):
        if user.get("user_id") == user_id:
            return user
    return None


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = find_user_by_id(user_id)
    if user is None:
        session.clear()
        return None
    return user


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if get_current_user() is None:
            flash("Please log in to access your placement tracker.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


@app.context_processor
def inject_current_user():
    return {"current_user": get_current_user()}


create_csv_files()


# Authentication routes
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if get_current_user() is not None:
        return redirect(url_for("home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password or not confirm_password:
            flash("Please fill in all fields.", "error")
            return render_template("signup.html", full_name=full_name, email=email), 400

        if not EMAIL_PATTERN.match(email):
            flash("Please enter a valid email address.", "error")
            return render_template("signup.html", full_name=full_name, email=email), 400

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("signup.html", full_name=full_name, email=email), 400

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html", full_name=full_name, email=email), 400

        if find_user_by_email(email) is not None:
            flash("An account with this email already exists.", "error")
            return render_template("signup.html", full_name=full_name, email=email), 409

        user_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        password_hash = generate_password_hash(password)

        append_csv_row(
            USERS_FILENAME,
            {
                "user_id": user_id,
                "full_name": full_name,
                "email": email,
                "password_hash": password_hash,
                "created_at": created_at,
            },
        )

        session.clear()
        session["user_id"] = user_id
        session["full_name"] = full_name
        flash(f"Account created! Welcome, {full_name}.", "success")
        return redirect(url_for("home"))

    return render_template("signup.html", full_name="", email="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user() is not None:
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("login.html", email=email), 400

        user = find_user_by_email(email)
        if user is None or not check_password_hash(user.get("password_hash", ""), password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", email=email), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        flash(f"Welcome back, {user['full_name']}!", "success")
        return redirect(url_for("home"))

    return render_template("login.html", email="")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# Home page
def count_records(filename, user_id):
    return len(get_user_records(filename, user_id))


@app.route("/")
@login_required
def home():
    user = get_current_user()
    user_id = user["user_id"]
    return render_template(
        "index.html",
        topic_count=count_records(TOPICS_FILENAME, user_id),
        mock_count=count_records(MOCK_FILENAME, user_id),
        application_count=count_records(APPLICATIONS_FILENAME, user_id),
    )


# Preparation Topics
@app.route("/topics", methods=["GET", "POST"])
@login_required
def topics():
    user = get_current_user()
    user_id = user["user_id"]

    if request.method == "POST":
        topic = request.form.get("topic", "").strip()
        category = request.form.get("category", "").strip()
        status = request.form.get("status", "").strip()

        if topic and category and status:
            append_csv_row(
                TOPICS_FILENAME,
                {
                    "user_id": user_id,
                    "topic": topic,
                    "category": category,
                    "status": status,
                },
            )
            flash("Preparation topic added successfully.", "success")
        else:
            flash("Please fill in all topic fields.", "error")

        return redirect(url_for("topics"))

    topics_list = get_user_records(TOPICS_FILENAME, user_id)
    return render_template("topics.html", topics=topics_list)


# Mock Test Scores
@app.route("/mock-tests", methods=["GET", "POST"])
@login_required
def mock_tests():
    user = get_current_user()
    user_id = user["user_id"]

    if request.method == "POST":
        test_name = request.form.get("test_name", "").strip()
        try:
            total_marks = int(request.form.get("total_marks", ""))
            obtained_marks = int(request.form.get("obtained_marks", ""))
        except ValueError:
            flash("Marks must be valid whole numbers.", "error")
            return redirect(url_for("mock_tests"))

        if not test_name or total_marks <= 0 or obtained_marks < 0 or obtained_marks > total_marks:
            flash("Invalid details. Please check the test name and marks.", "error")
            return redirect(url_for("mock_tests"))

        percentage = round((obtained_marks / total_marks) * 100, 2)

        append_csv_row(
            MOCK_FILENAME,
            {
                "user_id": user_id,
                "test_name": test_name,
                "total_marks": total_marks,
                "obtained_marks": obtained_marks,
                "percentage": percentage,
            },
        )
        flash("Mock test score saved successfully.", "success")
        return redirect(url_for("mock_tests"))

    tests_list = get_user_records(MOCK_FILENAME, user_id)
    return render_template("mock_tests.html", tests=tests_list)


# Company Applications
@app.route("/applications", methods=["GET", "POST"])
@login_required
def applications():
    user = get_current_user()
    user_id = user["user_id"]

    if request.method == "POST":
        company_name = request.form.get("company_name", "").strip()
        job_role = request.form.get("job_role", "").strip()
        application_date = request.form.get("application_date", "").strip()
        status = request.form.get("status", "").strip()

        if not company_name or not job_role or not application_date or not status:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("applications"))

        append_csv_row(
            APPLICATIONS_FILENAME,
            {
                "user_id": user_id,
                "company_name": company_name,
                "job_role": job_role,
                "application_date": application_date,
                "status": status,
            },
        )
        flash("Company application saved successfully.", "success")
        return redirect(url_for("applications"))

    applications_list = get_user_records(APPLICATIONS_FILENAME, user_id)
    return render_template(
        "applications.html",
        applications=applications_list,
    )


if __name__ == "__main__":
    app.run(debug=True)
