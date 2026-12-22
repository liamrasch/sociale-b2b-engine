"""Score and rank public.leads, printing a fixed-width table. Read-only."""
import re
import sys
import unicodedata
import os

import psycopg
from psycopg.rows import dict_row

from ingest import load_dotenv

QUERY = """
    SELECT id, company_name, contact_name, project_name, city, state,
           project_type, unit_count, status, notes
    FROM public.leads
    ORDER BY id ASC
"""

TARGET_STATES = {"AZ": "AZ", "ARIZONA": "AZ", "TX": "TX", "TEXAS": "TX",
                 "TN": "TN", "TENNESSEE": "TN"}
# Keys are casefolded with punctuation/spaces removed: "Multi-Family" -> "multifamily"
PROJECT_TYPES = {
    "multifamily": ("Multifamily", 30),
    "apartments": ("Apartments", 30),
    "studenthousing": ("Student Housing", 30),
    "mixeduse": ("Mixed-Use", 20),
    "seniorliving": ("Senior Living", 20),
}


def parse_units(value: object) -> int | None:
    if value is None:
        return None
    try:
        units = int(float(str(value).replace(",", "").strip()))
    except (ValueError, OverflowError):
        return None
    return units if units >= 0 else None


def score_lead(row: dict) -> tuple[int, str]:
    score = 0
    reasons = []

    state = TARGET_STATES.get(str(row.get("state") or "").strip().upper())
    if state:
        score += 30
        reasons.append(f"{state} +30")
    else:
        reasons.append("off-market state" if row.get("state") else "no state")

    key = re.sub(r"[\W_]", "", str(row.get("project_type") or "").casefold())
    if key in PROJECT_TYPES:
        label, points = PROJECT_TYPES[key]
        score += points
        reasons.append(f"{label} +{points}")
    else:
        reasons.append("low-fit type" if key else "no type")

    units = parse_units(row.get("unit_count"))
    if units is None:
        reasons.append("units unknown")
    else:
        points = 25 if units >= 200 else 15 if units >= 100 else 5 if units >= 50 else 0
        score += points
        reasons.append(f"{units} units +{points}")

    # Max is 85 without contact_role; thresholds unchanged from the CSV version
    tier = "T1" if score >= 80 else "T2" if score >= 55 else "T3"
    return score, f"{tier}: {', '.join(reasons)}"


def char_width(ch: str) -> int:
    if unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def fit(value: object, width: int) -> str:
    """One safe line, truncated/padded to exactly `width` terminal columns."""
    text = " ".join(str("-" if value is None or value == "" else value).split())
    # Drop control/format chars so DB text can't inject ANSI escapes or bidi overrides
    text = "".join(c for c in text if unicodedata.category(c)[0] != "C")
    if sum(map(char_width, text)) > width:
        kept, used = "", 0
        for c in text:
            used += char_width(c)
            if used > width - 3:
                break
            kept += c
        text = kept + "..."
    return text + " " * (width - sum(map(char_width, text)))


def print_table(rows: list[dict]) -> None:
    scored = [(*score_lead(r), r) for r in rows]
    # Stable sort: full ties keep the query's id order
    scored.sort(key=lambda s: (-s[0], str(s[2].get("company_name") or "").casefold()))

    widths = (4, 5, 26, 26, 20, 6)

    def line(*cells: object, why: str) -> str:
        return " | ".join([*map(fit, cells, widths), why])

    header = line("Rank", "Score", "Company", "Project", "City/ST", "Units", why="Why Ranked")
    print(header)
    print("-" * (len(header) + 40))
    for rank, (score, why, r) in enumerate(scored, 1):
        city = fit(r.get("city"), 13).rstrip()
        raw_state = str(r.get("state") or "")
        # Never cut a state to 2 chars: "NEVADA" would read as "NE"
        state = fit(TARGET_STATES.get(raw_state.strip().upper(), raw_state), 5).rstrip()
        print(line(rank, score, r.get("company_name"), r.get("project_name"),
                   f"{city}, {state}", parse_units(r.get("unit_count")), why=why))


def main() -> int:
    load_dotenv()
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("Missing DATABASE_URL in environment or .env file.", file=sys.stderr)
        return 1

    try:
        with psycopg.connect(database_url, prepare_threshold=None,
                             row_factory=dict_row) as conn:
            conn.read_only = True
            rows = conn.execute(QUERY).fetchall()
    except psycopg.Error as e:
        # Message withheld: connection-string errors can echo credentials
        print(f"Database error: {type(e).__name__} (sqlstate={e.sqlstate})", file=sys.stderr)
        return 1

    if not rows:
        print("No rows visible in public.leads (table is empty, or RLS is filtering this role).")
        return 0

    print_table(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())