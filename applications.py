from storage import add_record, read_records


def add_application():
    company = input("Enter company name: ")
    role = input("Enter job role: ")

    print("\nApplication status:")
    print("1. Applied")
    print("2. Interview")
    print("3. Selected")
    print("4. Rejected")

    choice = input("Enter status choice: ")

    statuses = {
        "1": "Applied",
        "2": "Interview",
        "3": "Selected",
        "4": "Rejected"
    }

    if choice not in statuses:
        print("Invalid status.")
        return

    fields = ["company", "role", "status"]

    record = {
        "company": company,
        "role": role,
        "status": statuses[choice]
    }

    add_record("applications.csv", fields, record)

    print("Company application added successfully.")


def view_applications():
    applications = read_records("applications.csv")

    if not applications:
        print("No company applications found.")
        return

    print("\n========== COMPANY APPLICATIONS ==========")

    for application in applications:
        print(
            "Company:", application["company"],
            "| Role:", application["role"],
            "| Status:", application["status"]
        )
