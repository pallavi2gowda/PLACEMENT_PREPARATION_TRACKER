import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import check_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app as tracker_app


class TestMultiStudentAuth(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_data_dir = tracker_app.app.config["DATA_DIR"]
        self.original_testing = tracker_app.app.config["TESTING"]
        self.original_secret = tracker_app.app.secret_key

        tracker_app.app.config["DATA_DIR"] = self.temp_dir.name
        tracker_app.app.config["TESTING"] = True
        tracker_app.app.secret_key = "test-secret-key"
        tracker_app.create_csv_files()

        self.client = tracker_app.app.test_client()

    def tearDown(self):
        tracker_app.app.config["DATA_DIR"] = self.original_data_dir
        tracker_app.app.config["TESTING"] = self.original_testing
        tracker_app.app.secret_key = self.original_secret
        self.temp_dir.cleanup()

    def _read_csv(self, filename):
        path = os.path.join(self.temp_dir.name, filename)
        with open(path, "r", newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def _signup(self, full_name, email, password, confirm_password=None, follow_redirects=False):
        if confirm_password is None:
            confirm_password = password
        return self.client.post(
            "/signup",
            data={
                "full_name": full_name,
                "email": email,
                "password": password,
                "confirm_password": confirm_password,
            },
            follow_redirects=follow_redirects,
        )

    def _login(self, email, password, follow_redirects=False):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=follow_redirects,
        )

    def _logout(self, follow_redirects=False):
        return self.client.post("/logout", follow_redirects=follow_redirects)

    def test_unauthenticated_routes_redirect_to_login(self):
        for route in ("/", "/topics", "/mock-tests", "/applications"):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 302, f"{route} should redirect")
            self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_signup_hashes_password_and_assigns_unique_user_id(self):
        res1 = self._signup("Alice Student", "alice@example.com", "secret123")
        self.assertEqual(res1.status_code, 302)
        self._logout()

        res2 = self._signup("Bob Student", "bob@example.com", "another456")
        self.assertEqual(res2.status_code, 302)

        users = self._read_csv("users.csv")
        self.assertEqual(len(users), 2)
        self.assertNotEqual(users[0]["user_id"], users[1]["user_id"])
        self.assertNotEqual(users[0]["password_hash"], "secret123")
        self.assertNotEqual(users[1]["password_hash"], "another456")
        self.assertTrue(check_password_hash(users[0]["password_hash"], "secret123"))
        self.assertTrue(check_password_hash(users[1]["password_hash"], "another456"))

    def test_duplicate_email_and_validation(self):
        res = self._signup("Alice", "alice@example.com", "pass123")
        self.assertEqual(res.status_code, 302)
        self._logout()

        dup = self._signup("Alice Two", " ALICE@EXAMPLE.COM ", "pass456")
        self.assertEqual(dup.status_code, 409)

        short_pw = self._signup("Short", "short@example.com", "123")
        self.assertEqual(short_pw.status_code, 400)

        mismatch = self._signup("Mismatch", "mismatch@example.com", "pass123", "pass999")
        self.assertEqual(mismatch.status_code, 400)

    def test_invalid_login_rejected(self):
        self._signup("Alice", "alice@example.com", "secret123")
        self._logout()

        bad_pw = self._login("alice@example.com", "wrongpass")
        self.assertEqual(bad_pw.status_code, 401)

        unknown = self._login("nobody@example.com", "secret123")
        self.assertEqual(unknown.status_code, 401)

        dashboard = self.client.get("/")
        self.assertEqual(dashboard.status_code, 302)
        self.assertTrue(dashboard.headers["Location"].endswith("/login"))

    def test_two_students_data_isolation_and_relogin(self):
        # Student A signs up and records personal data
        self._signup("Alice", "alice@example.com", "alicepass")
        self.client.post("/topics", data={"topic": "Alice Graphs", "category": "Coding", "status": "In Progress"})
        self.client.post("/topics", data={"topic": "Alice Probability", "category": "Aptitude", "status": "Completed"})
        self.client.post("/mock-tests", data={"test_name": "Alice Mock 1", "total_marks": "20", "obtained_marks": "18"})
        self.client.post(
            "/applications",
            data={
                "company_name": "AliceCorp",
                "job_role": "SDE Intern",
                "application_date": "2026-12-20",
                "status": "Interview",
            },
        )

        alice_home = self.client.get("/").get_data(as_text=True)
        self.assertIn("<h1>2</h1>", alice_home)
        self.assertIn("<h1>1</h1>", alice_home)
        self._logout()

        # Student B signs up and sees empty dashboard and none of Alice's data
        self._signup("Bob", "bob@example.com", "bobpass1")
        bob_empty_home = self.client.get("/").get_data(as_text=True)
        self.assertEqual(bob_empty_home.count("<h1>0</h1>"), 3)
        self.assertNotIn("Alice Graphs", self.client.get("/topics").get_data(as_text=True))
        self.assertNotIn("Alice Mock 1", self.client.get("/mock-tests").get_data(as_text=True))
        self.assertNotIn("AliceCorp", self.client.get("/applications").get_data(as_text=True))

        # Student B adds their own records
        self.client.post("/topics", data={"topic": "Bob System Design", "category": "Technical Interview", "status": "Not Started"})
        self.client.post("/mock-tests", data={"test_name": "Bob Mock A", "total_marks": "50", "obtained_marks": "40"})
        self.client.post(
            "/applications",
            data={
                "company_name": "BobLabs",
                "job_role": "Data Analyst",
                "application_date": "2026-12-21",
                "status": "Applied",
            },
        )

        bob_topics = self.client.get("/topics").get_data(as_text=True)
        bob_tests = self.client.get("/mock-tests").get_data(as_text=True)
        bob_apps = self.client.get("/applications").get_data(as_text=True)
        self.assertIn("Bob System Design", bob_topics)
        self.assertNotIn("Alice Graphs", bob_topics)
        self.assertIn("Bob Mock A", bob_tests)
        self.assertIn("80.0%", bob_tests)
        self.assertNotIn("Alice Mock 1", bob_tests)
        self.assertIn("BobLabs", bob_apps)
        self.assertNotIn("AliceCorp", bob_apps)
        self._logout()

        # Verify logout protects pages again
        self.assertEqual(self.client.get("/topics").status_code, 302)

        # Student A logs back in and retrieves previously saved data only
        login_res = self._login("alice@example.com", "alicepass")
        self.assertEqual(login_res.status_code, 302)

        alice_topics = self.client.get("/topics").get_data(as_text=True)
        alice_tests = self.client.get("/mock-tests").get_data(as_text=True)
        alice_apps = self.client.get("/applications").get_data(as_text=True)
        self.assertIn("Alice Graphs", alice_topics)
        self.assertIn("Alice Probability", alice_topics)
        self.assertNotIn("Bob System Design", alice_topics)
        self.assertIn("Alice Mock 1", alice_tests)
        self.assertIn("90.0%", alice_tests)
        self.assertNotIn("Bob Mock A", alice_tests)
        self.assertIn("AliceCorp", alice_apps)
        self.assertNotIn("BobLabs", alice_apps)

        # Verify CSV rows carry distinct user_ids
        users = {row["email"]: row["user_id"] for row in self._read_csv("users.csv")}
        topic_rows = self._read_csv("topics.csv")
        self.assertEqual(len(topic_rows), 3)
        self.assertEqual(
            sum(1 for row in topic_rows if row["user_id"] == users["alice@example.com"]),
            2,
        )
        self.assertEqual(
            sum(1 for row in topic_rows if row["user_id"] == users["bob@example.com"]),
            1,
        )

    def test_legacy_csv_migration_preserves_existing_records(self):
        with tempfile.TemporaryDirectory() as legacy_dir:
            tracker_app.app.config["DATA_DIR"] = legacy_dir

            with open(os.path.join(legacy_dir, "topics.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["topic", "category", "status"])
                w.writerow(["python", "Coding", "Not Started"])
                w.writerow(["java", "Aptitude", "In Progress"])

            with open(os.path.join(legacy_dir, "mock_tests.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["test_name", "total_marks", "obtained_marks", "percentage"])
                w.writerow(["python", "20", "15", "75.0"])

            with open(os.path.join(legacy_dir, "applications.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["company_name", "job_role", "application_date", "status"])
                w.writerow(["infosys", "manager", "2026-12-15", "Interview"])

            tracker_app.create_csv_files()
            # Running migration twice must be idempotent
            tracker_app.create_csv_files()

            with open(os.path.join(legacy_dir, "topics.csv"), "r", newline="", encoding="utf-8") as f:
                topics = list(csv.DictReader(f))
            self.assertEqual(len(topics), 2)
            self.assertEqual(topics[0]["user_id"], "legacy")
            self.assertEqual(topics[0]["topic"], "python")
            self.assertEqual(topics[1]["user_id"], "legacy")
            self.assertEqual(topics[1]["topic"], "java")

            with open(os.path.join(legacy_dir, "mock_tests.csv"), "r", newline="", encoding="utf-8") as f:
                tests = list(csv.DictReader(f))
            self.assertEqual(len(tests), 1)
            self.assertEqual(tests[0]["user_id"], "legacy")
            self.assertEqual(tests[0]["percentage"], "75.0")

            with open(os.path.join(legacy_dir, "applications.csv"), "r", newline="", encoding="utf-8") as f:
                apps = list(csv.DictReader(f))
            self.assertEqual(len(apps), 1)
            self.assertEqual(apps[0]["user_id"], "legacy")
            self.assertEqual(apps[0]["company_name"], "infosys")

            # New student cannot see legacy records
            self._signup("New Student", "new@example.com", "newpass1")
            home_html = self.client.get("/").get_data(as_text=True)
            self.assertEqual(home_html.count("<h1>0</h1>"), 3)
            self.assertNotIn("infosys", self.client.get("/applications").get_data(as_text=True))

    def test_mock_test_invalid_marks_handled(self):
        self._signup("Alice", "alice@example.com", "secret123")

        res_text = self.client.post(
            "/mock-tests",
            data={"test_name": "Bad", "total_marks": "abc", "obtained_marks": "10"},
            follow_redirects=True,
        )
        self.assertEqual(res_text.status_code, 200)
        self.assertIn("Marks must be valid whole numbers.", res_text.get_data(as_text=True))

        res_over = self.client.post(
            "/mock-tests",
            data={"test_name": "Over", "total_marks": "10", "obtained_marks": "20"},
            follow_redirects=True,
        )
        self.assertEqual(res_over.status_code, 200)
        self.assertIn("Invalid details.", res_over.get_data(as_text=True))
        self.assertEqual(len(self._read_csv("mock_tests.csv")), 0)


if __name__ == "__main__":
    unittest.main()
