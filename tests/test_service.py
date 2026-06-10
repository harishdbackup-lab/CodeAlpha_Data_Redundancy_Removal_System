from __future__ import annotations

import unittest
import uuid
from pathlib import Path

from data_redundancy_removal_system.service import RedundancyService


class RedundancyServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.test_id = uuid.uuid4().hex
        self.db_path = Path.cwd() / f"test_{self.test_id}.db"
        self.csv_path = Path.cwd() / f"test_{self.test_id}.csv"
        self.service = RedundancyService(self.db_path)
        self.service.initialize()

    def tearDown(self) -> None:
        for path in (self.db_path, self.csv_path):
            if path.exists():
                path.unlink()

    def test_inserts_unique_verified_record(self) -> None:
        result = self.service.submit_record(
            {
                "full_name": "Ada Lovelace",
                "email": "ada@example.com",
                "phone": "+1-202-555-0130",
                "address": "10 Logic Lane",
            }
        )

        self.assertEqual(result["status"], "unique_verified")
        self.assertEqual(self.service.dashboard_stats()["unique_records_stored"], 1)

    def test_rejects_invalid_record(self) -> None:
        result = self.service.submit_record(
            {
                "full_name": "A",
                "email": "bad-email",
                "phone": "123",
                "address": "No",
            }
        )

        self.assertEqual(result["status"], "invalid")
        self.assertEqual(self.service.dashboard_stats()["unique_records_stored"], 0)

    def test_classifies_exact_duplicate_as_redundant(self) -> None:
        record = {
            "full_name": "Grace Hopper",
            "email": "grace@example.com",
            "phone": "+1-202-555-0140",
            "address": "50 Compiler Road",
        }
        self.service.submit_record(record)
        result = self.service.submit_record(record)

        self.assertEqual(result["status"], "redundant")
        stats = self.service.dashboard_stats()
        self.assertEqual(stats["duplicates_removed"], 1)
        self.assertEqual(stats["unique_records_stored"], 1)

    def test_classifies_near_duplicate_as_false_positive(self) -> None:
        self.service.submit_record(
            {
                "full_name": "Katherine Johnson",
                "email": "katherine.johnson@example.com",
                "phone": "+1-202-555-0150",
                "address": "77 Orbit Street Hampton",
            }
        )
        result = self.service.submit_record(
            {
                "full_name": "Katherine Jonson",
                "email": "katherine.jonson@example.com",
                "phone": "+1-202-555-0150",
                "address": "77 Orbit St Hampton",
            }
        )

        self.assertEqual(result["status"], "false_positive")
        self.assertEqual(self.service.dashboard_stats()["unique_records_stored"], 1)

    def test_import_csv_counts_statuses(self) -> None:
        self.csv_path.write_text(
            "\n".join(
                [
                    "full_name,email,phone,address",
                    "Alan Turing,alan@example.com,+1-202-555-0160,1 Code Street",
                    "Alan Turing,alan@example.com,+1-202-555-0160,1 Code Street",
                    "Alen Turing,alen@example.com,+1-202-555-0160,1 Code St",
                    "Bad,bad-email,12,No",
                ]
            ),
            encoding="utf-8",
        )

        result = self.service.import_csv(self.csv_path)

        self.assertEqual(result["processed"], 4)
        self.assertEqual(result["unique_verified"], 1)
        self.assertEqual(result["redundant"], 1)
        self.assertEqual(result["false_positive"], 1)
        self.assertEqual(result["invalid"], 1)


if __name__ == "__main__":
    unittest.main()
