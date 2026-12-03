import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import duckdb

from src.ingest_raw import ingest_raw_telco_churn


class RawIngestionTest(unittest.TestCase):
    def test_raw_values_survive_and_empty_refresh_rolls_back(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "sample.csv"
            warehouse = Path(directory) / "snapshot.duckdb"
            source.write_text('customerID,TotalCharges\n001, \n002,\n003,""\n004,004.50\n')
            with source.open(newline="") as file:
                expected = [tuple(row) for row in list(csv.reader(file))[1:]]

            ingest_raw_telco_churn(source, warehouse)
            source.write_text("customerID,TotalCharges\n")
            with self.assertRaisesRegex(ValueError, "no customer rows"):
                ingest_raw_telco_churn(source, warehouse)

            with duckdb.connect(str(warehouse), read_only=True) as db:
                actual = db.execute("SELECT * FROM raw.telco_churn ORDER BY customerID").fetchall()
            self.assertEqual(actual, expected)
