import csv
import os
import sys
import re
import unicodedata
import psycopg

def load_dotenv() -> None:
    """Load simple KEY=value entries from .env without overriding existing variables."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(env_path):
        return

    with open(env_path, mode="r", encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if key:
                os.environ.setdefault(key, value)

NULLS = {"n/a", "na", "null", "none", "-", "tbd"}

def clean_text(v: str | None) -> str | None:
    v = unicodedata.normalize("NFC", v or "")
    v = re.sub(r"[\x00\u200b\u2060\ufeff]", "", v).strip()
    return None if not v or v.casefold() in NULLS else v

def parse_unit_count(raw: str | None) -> int | None:
    s = clean_text(raw)
    if s is None:
        return None
    if re.fullmatch(r"(\d+|\d{1,3}(,\d{3})+)(\.0+)?", s):
        n = int(s.split(".")[0].replace(",", ""))
        if n <= 100_000:
            return n
    print(f"Bad unit_count {s!r}, storing NULL", file=sys.stderr)
    return None

def clean_row(row: dict[str, str]) -> dict | None:
    """Normalize whitespace, blank values, and types for a single CSV row."""
    company = clean_text(row.get("company_name"))
    project = clean_text(row.get("project_name"))
    # Also rejects missing and punctuation-only names
    if not all(any(c.isalnum() for c in v or "") for v in (company, project)):
        return None

    def opt(field: str) -> str | None:
        return clean_text(row.get(field))

    state = opt("state")
    
    return {
        "company_name": company,
        "contact_name": opt("contact_name"),
        "project_name": project,
        "city": opt("city"),
        "state": state.upper() if state else None,
        "project_type": opt("project_type"),
        "unit_count": parse_unit_count(row.get("unit_count")),
        "status": opt("status"),
        "notes": opt("notes"),
    }

INSERT_SQL = """
    INSERT INTO leads (
        company_name, contact_name, project_name,
        city, state, project_type, unit_count, status, notes
    )
    VALUES (
        %(company_name)s, %(contact_name)s, %(project_name)s,
        %(city)s, %(state)s, %(project_type)s, %(unit_count)s,
        %(status)s, %(notes)s
    )
    ON CONFLICT DO NOTHING
"""

def ingest_csv(csv_path: str) -> None:
    load_dotenv()
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Missing DATABASE_URL in environment or .env file.")

    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    cleaned_rows = []
    skipped = 0
    with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        missing = {"company_name", "project_name"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns: {missing}")
        for raw_row in reader:
            if None in raw_row or None in raw_row.values():
                raise ValueError(f"Wrong column count near line {reader.line_num}")
            cleaned = clean_row(raw_row)
            if cleaned is None:
                skipped += 1
            else:
                cleaned_rows.append(cleaned)

    inserted = 0
    failed = 0
    with psycopg.connect(database_url, prepare_threshold=None) as conn:
        with conn.transaction(), conn.cursor() as cur:
            for i, r in enumerate(cleaned_rows, 1):
                try:
                    with conn.transaction():    # savepoint
                        cur.execute(INSERT_SQL, r)
                        inserted += cur.rowcount
                except (psycopg.DataError, psycopg.IntegrityError) as e:
                    failed += 1
                    print(f"Row {i}: {e.sqlstate}", file=sys.stderr)


    print(
        f"Done. Processed: {len(cleaned_rows)} | "
        f"Inserted: {inserted} | "
        f"Duplicates ignored: {len(cleaned_rows) - inserted - failed} | "
        f"Failed: {failed} | "
        f"Skipped (invalid company/project): {skipped}"
    )
    if failed:
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <path_to_csv>")
        sys.exit(1)
    ingest_csv(sys.argv[1])