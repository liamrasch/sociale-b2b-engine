# sociale-b2b-engine

Automated B2B lead ingestion, qualification, and tier-ranking pipeline for multi-family construction and commercial real estate projects in AZ, TX, and TN.

## Architecture

```text
[Raw Lead CSV]
      │
      ▼
[ingest.py]  ──► Strict CSV parsing, NFKC/NFC text cleaning, regex bounds,
      │          per-row savepoints, parameterized SQL, normalized dedup index
      ▼
[Supabase PostgreSQL (public.leads)]  ──► RLS enabled, anon/authenticated revoked
      │
      ▼
[scorer.py]  ──► Read-only query (dict_row), NULL-safe scoring engine,
                 fixed-width terminal tier table (T1 / T2 / T3)
```

## Quickstart

1. Install dependencies:
   ```bash
   pip install "psycopg[binary]"
   ```

2. Add your Supabase connection string (with `?sslmode=require`) to a local `.env` file:
   ```
   DATABASE_URL=postgresql://...
   ```

3. Ingest a CSV and run the scorer:
   ```bash
   python ingest.py real_leads_template.csv
   python scorer.py
   ```

## Scoring & Tier Logic

Current max score is **85** (pending `contact_role` column addition).

| Factor          | Points     | Criteria                                      |
|-----------------|------------|-----------------------------------------------|
| Market          | +30        | AZ / Arizona, TX / Texas, TN / Tennessee      |
| Project Type    | +20 – +30  | Multifamily, Apartments, Student Housing (+30)<br>Mixed-Use, Senior Living (+20) |
| Unit Count      | +0 – +25   | 200+ (+25), 100–199 (+15), 50–99 (+5)         |

**Tiers**

| Tier | Score Range |
|------|-------------|
| T1   | 80+         |
| T2   | 55–79       |
| T3   | < 55        |

## Roadmap

- [x] **V1**: Hardened CSV ingestion pipeline (`ingest.py`) with normalized deduplication and RLS-locked Supabase PostgreSQL (`public.leads`)
- [x] **V2**: Read-only Supabase scoring engine (`scorer.py`) with `NULL`-safe guards and ranked terminal table output
- [ ] **V3**: Real Sociale lead ingestion, `contact_role` schema addition, and `pytest` unit test suite
```