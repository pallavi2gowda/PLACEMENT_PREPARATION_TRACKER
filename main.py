from preparation import add_topic, view_topics
from mock_tests import add_test, view_tests
from applications import add_application, view_applications
from storage import read_records


def show_dashboard():
    topics = read_records("preparation.csv")
    tests = read_records("mock_tests.csv")
    applications = read_records("applications.csv")

    completed = sum(1 for topic in topics if topic["status"].lower() == "completed")

    print("\n========== PREPARATION DASHBOARD ==========")
    print("Total Preparation Topics:", len(topics))
    print("Completed Topics:", completed)
    print("Total Mock Tests:", len(tests))
    print("Total Company Applications:", len(applications))
    print("===========================================")


def main():
    while True:
        print("\n====================================")
        print("   PLACEMENT PREPARATION TRACKER")
        print("====================================")
        print("1. Manage Preparation Topics")
        print("2. Record Mock Test Scores")
        print("3. Manage Company Applications")
        print("4. View Preparation Dashboard")
        print("5. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":
            print("\n1. Add Topic")
            print("2. View Topics")
            sub_choice = input("Enter your choice: ")

            if sub_choice == "1":
                add_topic()
            elif sub_choice == "2":
                view_topics()
            else:
                print("Invalid choice.")

        elif choice == "2":
            print("\n1. Add Mock Test")
            print("2. View Mock Tests")
            sub_choice = input("Enter your choice: ")

            if sub_choice == "1":
                add_test()
            elif sub_choice == "2":
                view_tests()
            else:
                print("Invalid choice.")

        elif choice == "3":
            print("\n1. Add Company Application")
            print("2. View Applications")
            sub_choice = input("Enter your choice: ")

            if sub_choice == "1":
                add_application()
            elif sub_choice == "2":
                view_applications()
            else:
                print("Invalid choice.")

        elif choice == "4":
            show_dashboard()

        elif choice == "5":
            print("Thank you for using Placement Preparation Tracker!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
