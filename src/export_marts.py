"""Export the DuckDB marts to CSV for the dashboard and other BI tools."""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DUCKDB_PATH = ROOT / "data/churn.duckdb"
EXPORTS_DIR = ROOT / "exports"


def export_marts_to_csv(db_path: Path = DUCKDB_PATH, exports_dir: Path = EXPORTS_DIR) -> None:
    with duckdb.connect(str(db_path), read_only=True) as conn:
        tables = conn.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'marts' AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """
        ).fetchall()
        if not tables:
            raise ValueError("No tables found in schema 'marts'. Run dbt build first.")

        exports_dir.mkdir(parents=True, exist_ok=True)
        for (name,) in tables:
            if not name.isidentifier():
                raise ValueError(f"Unexpected mart table name: {name!r}")
            output = exports_dir / f"{name}.csv"
            (rows,) = conn.execute(
                f'COPY marts."{name}" TO ? (HEADER)',
                [str(output)],
            ).fetchone()
            print(f"Exported {name}.csv ({rows:,} rows)")


if __name__ == "__main__":
    export_marts_to_csv()
