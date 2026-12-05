# sociale-b2b-engine

Automated B2B lead discovery, qualification, and tier-ranking pipeline for multi-family construction and commercial real estate decision-makers (AZ, TX, TN, FL).

## Architecture

```text
[Raw Lead CSV / Permit Feed]
        │
        ▼
[load_and_score()]   ──► Input normalization (.strip().upper(), type safety)
        │
        ▼
[score_lead()]       ──► Python 3.10+ match/case structural scoring engine
        │                (Market × Project Type × Unit Count × Decision-Maker Role)
        ▼
[export_qualified()] ──► Tier 1 / Tier 2 / Tier 3 ranked outreach CSV
```

## Quickstart

```bash
git clone https://github.com
cd sociale-b2b-engine
python scorer.py
```

## Scoring & Tier Logic

* **Tier 1 – Priority:** High unit-count multi-family projects in core markets (AZ, TX, TN) with executive or procurement contacts
* **Tier 2 – Qualified:** Mid-scale or secondary-market projects (including FL) that clear minimum unit thresholds
* **Tier 3 – Low Fit:** Early-stage or below-threshold leads retained for future permit monitoring

## Roadmap

* [x] **V1:** Deterministic `match/case` scoring engine, CSV ingestion, and ranked tier export (`scorer.py`)
* [ ] **V2:** Automated public permit ingestion + `pytest` unit test suite
* [ ] **V3:** Persistent storage (SQLite/PostgreSQL) + property-specific B2B outreach briefs
