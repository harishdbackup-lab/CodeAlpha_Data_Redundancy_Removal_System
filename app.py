from __future__ import annotations

import argparse
from pathlib import Path

from data_redundancy_removal_system.service import RedundancyService
from data_redundancy_removal_system.web import run_server


DEFAULT_DB = Path("redundancy_system.db")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Data Redundancy Removal System")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")

    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("serve", help="Run the web dashboard")
    import_parser = subparsers.add_parser("import", help="Import records from CSV")
    import_parser.add_argument("csv_path", help="CSV file with full_name,email,phone,address columns")
    subparsers.add_parser("reset", help="Reset the database")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    service = RedundancyService(args.db)

    if args.command == "reset":
        service.reset_database()
        print(f"Database reset: {args.db}")
        return

    service.initialize()

    if args.command == "import":
        result = service.import_csv(args.csv_path)
        print("CSV import complete")
        print(f"Processed: {result['processed']}")
        print(f"Inserted unique records: {result['unique_verified']}")
        print(f"Redundant duplicates: {result['redundant']}")
        print(f"Near-duplicate false positives: {result['false_positive']}")
        print(f"Invalid records: {result['invalid']}")
        return

    run_server(service)


if __name__ == "__main__":
    main()
