# Churn Analytics Pipeline — Progress

## Current status

The pipeline now delivers the dashboard, recommendation and dbt lineage alongside the warehouse and eight CSV exports. [Run instructions and findings](README.md)

| Verification | Result on the IBM sample |
| --- | --- |
| Build from a clean directory and rebuild from the same input | Both runs passed all 180 dbt tests across nine models. The eight exported CSVs and dashboard HTML were byte-identical across runs. |
| Compare the warehouse and marts with the source CSV | All 147,903 raw field values and all 7,043 customer IDs matched. Independent calculations reproduced churn counts, lost charges and the retained charges for every outreach group. |
| Validate bad input | A malformed historical charge stopped the refresh. The previously published DuckDB file, eight CSVs and HTML retained their original hashes. |
| Check delivery | All three Python tests passed. The four dashboard pages opened from the local HTML file, and the docs service served the lineage catalog. |

The four phases below record earlier milestones. Their counts and commands describe those earlier builds.

## Phase 1: Dockerized Python 3.12 Environment & Raw Ingestion (Completed)

### What's Done
- Verified raw dataset at `data/raw/telco_churn.csv` (`7,043` rows, `21` columns).
- Pinned dependencies in `requirements.txt`:
  - `dbt-core==1.12.8`
  - `dbt-duckdb==1.11.1`
  - `duckdb==1.5.5`
- Created `Dockerfile` (`FROM python:3.12-slim`), `.gitignore`, and `.dockerignore` (both excluding `*.duckdb`, `*.duckdb.wal`, `*.duckdb.tmp`, and dbt artifacts).
- Implemented `src/ingest_raw.py` to load `data/raw/telco_churn.csv` into `data/churn.duckdb` (`raw.telco_churn`) with `all_varchar = true` so raw values (including blank `TotalCharges`) are preserved without loss.

### What's Verified (inside Docker with `-v "<project path>:/app"`)
- `docker build -t churn-analytics-pipeline .` -> exited with code `0` (`churn-analytics-pipeline:latest`).
- `python --version` -> `Python 3.12.16`.
- `dbt --version` -> `dbt-core 1.12.8`, `dbt-duckdb 1.11.1`.
- `python src/ingest_raw.py` ->
  - `Database path: data/churn.duckdb`
  - `Table: raw.telco_churn`
  - `Row count: 7043`
  - `Column count: 21`
  - `Distinct customerID: 7043`
- Host persistence check -> `data/churn.duckdb` (`536,576` bytes) persists on the host after container exit.

### What's Next
- **Phase 2:** Completed (see below).

---

## Phase 2: dbt Project Setup & Staging Layer (Completed)

### What's Done
- Updated `Dockerfile` to install `git` so `dbt debug` passes all dependency checks cleanly inside Docker.
- Configured dbt inside `dbt/`:
  - `dbt/dbt_project.yml` (project `churn_analytics`, `staging` schema materialized as `view`).
  - `dbt/profiles.yml` (used with `--profiles-dir dbt`, pointing at `data/churn.duckdb`).
  - `dbt/macros/generate_schema_name.sql` (clean custom schema names such as `staging` instead of `main_staging`).
  - `dbt/models/staging/sources.yml` (`raw.telco_churn` source with `unique` + `not_null` tests on `customerID`).
- Implemented `dbt/models/staging/stg_telco_customers.sql` using CTEs (`source_raw`, `renamed_and_cleaned`) and lowercase `snake_case` columns:
  - Handled the `11` rows with blank whitespace `TotalCharges` (`' '`) using `try_cast(nullif(trim("TotalCharges"), '') as decimal(10, 2))` so they are stored as `NULL` (not `0`).
  - Added typed numeric columns (`tenure`, `monthly_charges`, `total_charges`) and boolean indicators (`is_senior_citizen`, `is_churned`).
- Added `dbt/tests/generic/accepted_range.sql` and `dbt/models/staging/schema.yml` with descriptions and tests (`unique`, `not_null`, `accepted_values` on all categorical columns, `accepted_range` on `tenure` `0..72`, `monthly_charges > 0`, and `total_charges >= 0`).

### What's Verified (inside Docker with `-v "<project path>:/app"`)
- `dbt debug --project-dir dbt --profiles-dir dbt` -> `All checks passed!` (`profiles.yml` valid, `dbt_project.yml` valid, `git` OK, DuckDB connection OK).
- `dbt build --project-dir dbt --profiles-dir dbt` -> `Done. PASS=48 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=48` (`1` view model `staging.stg_telco_customers` + `47` data tests).
- `staging.stg_telco_customers` DuckDB check -> `7,043` rows, `7,043` distinct `customer_id`, `11` `NULL` `total_charges`, `0` zero `total_charges`, `tenure` min `0` / max `72`, `monthly_charges` min `18.25` / max `118.75`.

### What's Next
- **Phase 3:** Completed (see below).

---

## Phase 3: Churn Analytics Marts, Reconciliation Tests & Exports (Completed)

### What's Done
- Updated `dbt/dbt_project.yml` to materialize `marts` models as `table` in schema `marts`.
- Created shared macro `dbt/macros/churn_segment_metrics.sql` to avoid duplicating segment KPI aggregations.
- Created live reconciliation tests:
  - `dbt/tests/generic/reconciles_customer_count.sql`: compares each mart's customer total against live `count(*)` of `stg_telco_customers` (no hardcoded counts).
  - `dbt/tests/assert_mart_at_risk_customers_reconciles.sql`: reconciles `mart_at_risk_customers` customer count and `monthly_charges` sum live against `stg_telco_customers`.
- Built 7 mart models in `dbt/models/marts/` using CTEs and lowercase `snake_case`:
  - `fct_churn_kpis.sql` (overall KPIs with `monthly_revenue_lost`)
  - `mart_churn_by_contract.sql`
  - `mart_churn_by_tenure_bucket.sql`
  - `mart_churn_by_payment_method.sql`
  - `mart_churn_by_internet_service.sql`
  - `mart_revenue_lost_vs_retained.sql`
  - `mart_at_risk_customers.sql` (retained month-to-month customers with fiber optic or electronic check)
- Documented every mart and column with plain-language descriptions and tests in `dbt/models/marts/schema.yml`.
- Created `src/export_marts.py` to export all `7` mart tables to `exports/*.csv` for Looker Studio.

### What's Verified (inside Docker with `-v "<project path>:/app"`)
- `dbt build --project-dir dbt --profiles-dir dbt` -> `Done. PASS=174 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=174` (`7` table models, `1` view model, `166` data tests including live reconciliation tests).
- `python src/export_marts.py` -> exported all `7` CSV files into `exports/` (`fct_churn_kpis.csv`, `mart_at_risk_customers.csv`, `mart_churn_by_contract.csv`, `mart_churn_by_internet_service.csv`, `mart_churn_by_payment_method.csv`, `mart_churn_by_tenure_bucket.csv`, `mart_revenue_lost_vs_retained.csv`).
- Overall churn sanity check confirmed: `1,869` churned of `7,043` customers (`26.54%`), `$139,130.85` `monthly_revenue_lost`.

### What's Next
- **Phase 4:** Completed (see below).

---

## Phase 4: One-Command Orchestration, Docs & Clean-State Verification (Completed)

### What's Done
- Created `docker-compose.yml`:
  - `pipeline` service: runs `python src/ingest_raw.py && dbt build --project-dir dbt --profiles-dir dbt && python src/export_marts.py` via `sh -ec` (fails loudly on any error).
  - `docs` service (`profiles: ["docs"]`, excluded from default `docker compose up`): runs `dbt docs generate` then `dbt docs serve --host 0.0.0.0 --port 8080 --no-browser` with port `8080:8080`.
- Updated `.gitignore` to ignore `data/raw/` while keeping `exports/` tracked. Note: `.git` is not initialized in this workspace yet (`git status` returned `fatal: not a git repository`), so `git rm --cached -r data/raw` was not applicable (no files are tracked yet; `data/raw/telco_churn.csv` remains intact on disk).
- Created `README.md` covering project overview, architecture (`raw -> staging -> marts`), Telco dataset download & placement instructions (`data/raw/telco_churn.csv`), Windows PowerShell run/test commands, and `dbt docs` usage.

### What's Verified
- **Clean-state test:** Deleted `data/churn.duckdb` and `exports/*.csv` (`duckdb exists: False`, `exports count: 0`), ran `docker compose up --abort-on-container-exit --exit-code-from pipeline`:
  - Exit code: `0`
  - Ingestion: `Row count: 7043`, `Column count: 21`, `Distinct customerID: 7043`
  - `dbt build`: `Done. PASS=174 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=174` (`7` table models, `1` view model, `166` data tests)
  - All `7` CSVs recreated in `exports/`.
- **Idempotency test (Run 2):** Re-ran `docker compose up --abort-on-container-exit --exit-code-from pipeline` without deleting `data/churn.duckdb`:
  - Exit code: `0`
  - Ingestion: `Row count: 7043`, `Column count: 21`, `Distinct customerID: 7043`
  - `dbt build`: `Done. PASS=174 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=174`
- **`dbt docs generate`:** Exited with `0`; generated `dbt/target/index.html`, `dbt/target/manifest.json`, and `dbt/target/catalog.json`.

### What's Next
- Pipeline is complete. Optionally initialize Git (`git init`) and commit, or launch Looker Studio using `exports/*.csv` and `docker compose --profile docs up docs` for lineage/docs.



