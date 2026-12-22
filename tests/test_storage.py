import unittest
import os
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from storage import add_record, read_records


class TestStorage(unittest.TestCase):

    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".csv"
        )
        self.filename = self.temp_file.name
        self.temp_file.close()

    def tearDown(self):
        if os.path.exists(self.filename):
            os.remove(self.filename)

    def test_add_and_read_record(self):
        fields = ["name", "score"]

        record = {
            "name": "Python Test",
            "score": 90
        }

        add_record(self.filename, fields, record)

        records = read_records(self.filename)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["name"], "Python Test")
        self.assertEqual(records[0]["score"], "90")

    def test_read_empty_file(self):
        records = read_records(self.filename)

        self.assertEqual(records, [])


if __name__ == "__main__":
    unittest.main()
