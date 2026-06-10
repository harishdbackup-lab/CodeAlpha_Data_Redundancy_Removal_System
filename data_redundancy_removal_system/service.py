from __future__ import annotations

import csv
from pathlib import Path

from .database import connect, initialize_database, reset_database, rows_to_dicts
from .matching import NEAR_DUPLICATE_THRESHOLD, is_exact_duplicate, weighted_similarity
from .validation import validate_record


class RedundancyService:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    def initialize(self) -> None:
        initialize_database(self.db_path)

    def reset_database(self) -> None:
        reset_database(self.db_path)

    def submit_record(self, record: dict, source: str = "web_form") -> dict:
        self.initialize()
        is_valid, errors, normalized = validate_record(record)

        if not is_valid:
            reason = "; ".join(errors)
            return self._log_submission(normalized, source, "invalid", reason)

        existing_records = self.list_records()

        for existing in existing_records:
            if is_exact_duplicate(normalized, existing):
                return self._log_submission(
                    normalized,
                    source,
                    "redundant",
                    "Exact duplicate detected by email or name plus phone",
                    matched_record_id=existing["id"],
                    similarity_score=1.0,
                )

        best_match = None
        best_score = 0.0
        for existing in existing_records:
            score = weighted_similarity(normalized, existing)
            if score > best_score:
                best_score = score
                best_match = existing

        if best_match and best_score >= NEAR_DUPLICATE_THRESHOLD:
            return self._log_submission(
                normalized,
                source,
                "false_positive",
                "Near-duplicate detected by similarity matching",
                matched_record_id=best_match["id"],
                similarity_score=best_score,
            )

        record_id = self._insert_record(normalized, source)
        return self._log_submission(
            normalized,
            source,
            "unique_verified",
            "Record validated and stored",
            matched_record_id=record_id,
        )

    def import_csv(self, csv_path: str | Path) -> dict:
        self.initialize()
        counters = {
            "processed": 0,
            "unique_verified": 0,
            "redundant": 0,
            "false_positive": 0,
            "invalid": 0,
        }

        with Path(csv_path).open(newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            required = {"full_name", "email", "phone", "address"}
            missing = required.difference(reader.fieldnames or [])
            if missing:
                missing_fields = ", ".join(sorted(missing))
                raise ValueError(f"CSV is missing required columns: {missing_fields}")

            for row in reader:
                result = self.submit_record(row, source="csv_import")
                counters["processed"] += 1
                counters[result["status"]] += 1

        return counters

    def list_records(self) -> list[dict]:
        self.initialize()
        with connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, full_name, normalized_name, email, normalized_email,
                       phone, normalized_phone, address, normalized_address,
                       source, created_at
                FROM records
                ORDER BY id DESC
                """
            )
            return rows_to_dicts(rows)

    def recent_submissions(self, limit: int = 10) -> list[dict]:
        self.initialize()
        with connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, full_name, email, phone, address, source, status,
                       reason, matched_record_id, similarity_score, created_at
                FROM submissions
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            )
            return rows_to_dicts(rows)

    def dashboard_stats(self) -> dict:
        self.initialize()
        with connect(self.db_path) as conn:
            total_processed = conn.execute("SELECT COUNT(*) FROM submissions").fetchone()[0]
            duplicates_removed = conn.execute(
                """
                SELECT COUNT(*)
                FROM submissions
                WHERE status IN ('redundant', 'false_positive')
                """
            ).fetchone()[0]
            unique_records = conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
            invalid_records = conn.execute(
                "SELECT COUNT(*) FROM submissions WHERE status = 'invalid'"
            ).fetchone()[0]

        return {
            "total_records": total_processed,
            "duplicates_removed": duplicates_removed,
            "unique_records_stored": unique_records,
            "invalid_records": invalid_records,
        }

    def _insert_record(self, record: dict, source: str) -> int:
        with connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO records (
                    full_name, normalized_name, email, normalized_email,
                    phone, normalized_phone, address, normalized_address, source
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["full_name"],
                    record["normalized_name"],
                    record["email"],
                    record["normalized_email"],
                    record["phone"],
                    record["normalized_phone"],
                    record["address"],
                    record["normalized_address"],
                    source,
                ),
            )
            return int(cursor.lastrowid)

    def _log_submission(
        self,
        record: dict,
        source: str,
        status: str,
        reason: str,
        matched_record_id: int | None = None,
        similarity_score: float | None = None,
    ) -> dict:
        with connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO submissions (
                    full_name, email, phone, address, source, status, reason,
                    matched_record_id, similarity_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.get("full_name"),
                    record.get("email"),
                    record.get("phone"),
                    record.get("address"),
                    source,
                    status,
                    reason,
                    matched_record_id,
                    similarity_score,
                ),
            )
            submission_id = int(cursor.lastrowid)

        return {
            "submission_id": submission_id,
            "status": status,
            "reason": reason,
            "matched_record_id": matched_record_id,
            "similarity_score": similarity_score,
        }
