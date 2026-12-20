



from storage import add_record, read_records


def add_topic():
    topic = input("Enter topic name: ")
    category = input("Enter category (Aptitude/Coding/Interview): ")
    status = input("Enter status (Not Started/In Progress/Completed): ")

    fields = ["topic", "category", "status"]

    record = {
        "topic": topic,
        "category": category,
        "status": status
    }

    add_record("preparation.csv", fields, record)
    print("Preparation topic added successfully.")


def view_topics():
    topics = read_records("preparation.csv")

    if not topics:
        print("No preparation topics found.")
        return

    print("\n========== PREPARATION TOPICS ==========")

    for topic in topics:
        print(
            "Topic:", topic["topic"],
            "| Category:", topic["category"],
            "| Status:", topic["status"]
        )
