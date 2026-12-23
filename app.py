from flask import Flask, render_template, request, redirect
import csv
import os

app = Flask(__name__)

# Create data folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# CSV file paths
TOPICS_FILE = os.path.join(DATA_DIR, "topics.csv")
MOCK_FILE = os.path.join(DATA_DIR, "mock_tests.csv")
APPLICATIONS_FILE = os.path.join(DATA_DIR, "applications.csv")


# Create CSV files with headings if they do not exist
def create_csv_files():
    files = {
        TOPICS_FILE: ["topic", "category", "status"],
        MOCK_FILE: [
            "test_name",
            "total_marks",
            "obtained_marks",
            "percentage"
        ],
        APPLICATIONS_FILE: [
            "company_name",
            "job_role",
            "application_date",
            "status"
        ]
    }

    for file_path, headings in files.items():
        if not os.path.exists(file_path):
            with open(file_path, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(headings)


create_csv_files()


# Home page
def count_records(file_path):
    with open(file_path, "r", newline="", encoding="utf-8") as file:
        return len(list(csv.DictReader(file)))


@app.route("/")
def home():
    return render_template(
        "index.html",
        topic_count=count_records(TOPICS_FILE),
        mock_count=count_records(MOCK_FILE),
        application_count=count_records(APPLICATIONS_FILE)
    )


# Preparation Topics
@app.route("/topics", methods=["GET", "POST"])
def topics():
    if request.method == "POST":
        topic = request.form["topic"].strip()
        category = request.form["category"]
        status = request.form["status"]

        if topic:
            with open(TOPICS_FILE, "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([topic, category, status])

        return redirect("/topics")

    with open(TOPICS_FILE, "r", newline="", encoding="utf-8") as file:
        topics_list = list(csv.DictReader(file))

    return render_template("topics.html", topics=topics_list)


# Mock Test Scores
@app.route("/mock-tests", methods=["GET", "POST"])
def mock_tests():
    if request.method == "POST":
        test_name = request.form["test_name"].strip()
        total_marks = int(request.form["total_marks"])
        obtained_marks = int(request.form["obtained_marks"])

        if not test_name or total_marks <= 0 or obtained_marks < 0 or obtained_marks > total_marks:
            return "Invalid details. Please check the test name and marks."

        percentage = round((obtained_marks / total_marks) * 100, 2)

        with open(MOCK_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                test_name,
                total_marks,
                obtained_marks,
                percentage
            ])

        return redirect("/mock-tests")

    with open(MOCK_FILE, "r", newline="", encoding="utf-8") as file:
        tests_list = list(csv.DictReader(file))

    return render_template("mock_tests.html", tests=tests_list)


# Company Applications
@app.route("/applications", methods=["GET", "POST"])
def applications():
    if request.method == "POST":
        company_name = request.form["company_name"].strip()
        job_role = request.form["job_role"].strip()
        application_date = request.form["application_date"]
        status = request.form["status"]

        if not company_name or not job_role or not application_date:
            return "Please fill in all required fields."

        with open(APPLICATIONS_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                company_name,
                job_role,
                application_date,
                status
            ])

        return redirect("/applications")

    with open(APPLICATIONS_FILE, "r", newline="", encoding="utf-8") as file:
        applications_list = list(csv.DictReader(file))

    return render_template(
        "applications.html",
        applications=applications_list
    )


if __name__ == "__main__":
    app.run(debug=True)
