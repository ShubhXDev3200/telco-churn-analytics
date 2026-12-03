"""Load the raw Telco customer churn CSV into DuckDB without type inference."""

import csv
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV_PATH = ROOT / "data/raw/telco_churn.csv"
DUCKDB_PATH = ROOT / "data/churn.duckdb"


def ingest_raw_telco_churn(csv_path: Path = RAW_CSV_PATH, db_path: Path = DUCKDB_PATH) -> None:
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        headers = next(csv.reader(source), [])
    unique_names = {name.casefold() for name in headers}
    if not headers or not all(headers) or len(unique_names) != len(headers):
        raise ValueError("The raw CSV needs a header with unique, nonempty column names.")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db_path)) as conn:
        conn.begin()
        conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
        # Preserve empty strings too. DuckDB otherwise treats an empty CSV field as SQL NULL.
        conn.execute(
            """
            CREATE OR REPLACE TABLE raw.telco_churn AS
            SELECT * FROM read_csv(?, header = true, delim = ',', all_varchar = true, force_not_null = ?)
            """,
            [str(csv_path), headers],
        )
        rows, customers = conn.execute(
            'SELECT count(*), count(DISTINCT "customerID") FROM raw.telco_churn'
        ).fetchone()
        if not rows:
            raise ValueError("The raw CSV contains no customer rows.")
        conn.commit()
    print(f"Loaded {rows:,} rows, {len(headers)} columns and {customers:,} distinct IDs into raw.telco_churn.")


if __name__ == "__main__":
    ingest_raw_telco_churn()
