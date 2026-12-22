import csv
import os

def add_record(filename, fields, record):
    file_exists = os.path.exists(filename)

    with open(filename, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)

        if not file_exists or os.path.getsize(filename) == 0:
            writer.writeheader()

        writer.writerow(record)


def read_records(filename):
    if not os.path.exists(filename):
        return []

    with open(filename, "r", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)
