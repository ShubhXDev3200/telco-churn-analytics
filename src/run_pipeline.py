"""Rebuild and check the snapshot before publishing its warehouse, exports and dashboard."""

import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import duckdb

from build_dashboard import build_dashboard
from export_marts import export_marts_to_csv
from ingest_raw import ROOT, DUCKDB_PATH, ingest_raw_telco_churn


def publish(staged: Path, files: list[Path]) -> None:
    """Replace each completed file and restore earlier files if publication fails."""
    backups = staged / "previous"
    replaced = []
    try:
        for relative in files:
            destination = ROOT / relative
            backup = backups / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, backup)
            (staged / relative).replace(destination)
            replaced.append(relative)
    except OSError:
        for relative in reversed(replaced):
            backup = backups / relative
            if backup.exists():
                backup.replace(ROOT / relative)
            else:
                (ROOT / relative).unlink()
        raise


def main() -> None:
    DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # A DuckDB writer lock prevents simultaneous refreshes, and releases on process exit.
    with duckdb.connect(str(DUCKDB_PATH.parent / ".refresh-lock.duckdb")), TemporaryDirectory(
        dir=ROOT, prefix=".churn-build-"
    ) as temporary:
        staged = Path(temporary)
        warehouse = DUCKDB_PATH.relative_to(ROOT)
        dashboard = Path("dashboard/index.html")
        ingest_raw_telco_churn(db_path=staged / warehouse)
        env = {**os.environ, "CHURN_DUCKDB_PATH": str(staged / warehouse)}
        for command in (["build"], ["docs", "generate", "--no-compile", "--static"]):
            subprocess.run(
                ["dbt", *command, "--project-dir", "dbt", "--profiles-dir", "dbt"],
                cwd=ROOT, env=env, check=True,
            )
        export_marts_to_csv(staged / warehouse, staged / "exports")
        build_dashboard(staged / "exports", staged / dashboard)
        exports = sorted(path.relative_to(staged) for path in (staged / "exports").glob("*.csv"))
        publish(staged, [warehouse, *exports, dashboard])
    print("Published data/churn.duckdb, exports/*.csv and dashboard/index.html.")


if __name__ == "__main__":
    main()
