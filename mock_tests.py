
from storage import add_record, read_records


def add_test():
    test_name = input("Enter test name: ")
    score = float(input("Enter marks obtained: "))
    total = float(input("Enter total marks: "))

    if total <= 0 or score < 0 or score > total:
        print("Invalid marks. Please enter valid scores.")
        return

    percentage = round((score / total) * 100, 2)

    fields = ["test_name", "score", "total", "percentage"]

    record = {
        "test_name": test_name,
        "score": score,
        "total": total,
        "percentage": percentage
    }

    add_record("mock_tests.csv", fields, record)

    print("Mock test recorded successfully.")
    print("Your percentage is:", percentage, "%")


def view_tests():
    tests = read_records("mock_tests.csv")

    if not tests:
        print("No mock test records found.")
        return

    print("\n========== MOCK TEST RESULTS ==========")

    for test in tests:
        print(
            "Test:", test["test_name"],
            "| Score:", test["score"],
            "/", test["total"],
            "| Percentage:", test["percentage"], "%"
        )
