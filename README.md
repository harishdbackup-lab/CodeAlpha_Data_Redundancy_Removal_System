# CodeAlpha Data Redundancy Removal System

A complete Python + SQLite data validation and deduplication system that detects redundant records, identifies near-duplicates as false positives, validates incoming data, and stores only unique verified entries.

## Features

- SQLite-backed record storage
- CSV import from the command line
- Web form for single-record entry
- Exact duplicate detection classified as `redundant`
- Similarity-based near-duplicate detection classified as `false_positive`
- Validation for name, email, phone, and address
- Inserts only `unique_verified` records into the main records table
- Dashboard showing:
  - Total records processed
  - Duplicates removed
  - Unique records stored
- Sample CSV data included
- Unit tests for validation, duplicate detection, and CSV import

## Project Structure

```text
Data Redundancy Removal System/
  app.py
  requirements.txt
  README.md
  data/
    sample_records.csv
  data_redundancy_removal_system/
    __init__.py
    database.py
    matching.py
    service.py
    validation.py
    web.py
  tests/
    test_service.py
```

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install requirements:

```bash
pip install -r requirements.txt
```

No third-party packages are required.

## Run the Web App

```bash
python app.py
```

Open:

```text
http://localhost:8000
```

The web app provides:

- Dashboard metrics
- Single-record submission form
- Recent processing results
- Stored unique records

## Import Sample CSV

```bash
python app.py import data\sample_records.csv
```

The CSV must contain these columns:

```text
full_name,email,phone,address
```

## Reset the Database

```bash
python app.py reset
```

The default SQLite database is:

```text
redundancy_system.db
```

You can use a custom database path:

```bash
python app.py --db custom.db import data\sample_records.csv
python app.py --db custom.db serve
```

## Run Tests

```bash
python -m unittest discover -s tests
```

## Classification Rules

Incoming records go through this flow:

1. Validate required fields and formats.
2. Normalize name, email, phone, and address.
3. Check exact duplicates by email or by normalized name plus phone.
4. Check near-duplicates using weighted similarity across name, email, phone, and address.
5. Insert the record only when it is valid, unique, and verified.

Statuses are logged in the `submissions` table:

- `unique_verified`: inserted into `records`
- `redundant`: exact duplicate, not inserted
- `false_positive`: near-duplicate, not inserted
- `invalid`: failed validation, not inserted
