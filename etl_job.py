import csv
import sqlite3
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def extract(csv_path: str) -> list[dict]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    logger.info("Extracted %d rows from %s", len(rows), csv_path)
    return rows


def transform(rows: list[dict]) -> list[dict]:
    transformed = []
    for row in rows:
        cleaned = {k.strip().lower().replace(" ", "_"): v.strip() for k, v in row.items()}
        transformed.append(cleaned)
    logger.info("Transformed %d rows", len(transformed))
    return transformed


def load(rows: list[dict], db_path: str, table: str) -> None:
    if not rows:
        logger.warning("No rows to load")
        return
    conn = sqlite3.connect(db_path)
    try:
        columns = list(rows[0].keys())
        placeholders = ", ".join("?" for _ in columns)
        col_defs = ", ".join(f"{c} TEXT" for c in columns)
        conn.execute(f"CREATE TABLE IF NOT EXISTS {table} ({col_defs})")
        conn.executemany(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
            [tuple(row[c] for c in columns) for row in rows],
        )
        conn.commit()
        logger.info("Loaded %d rows into %s.%s", len(rows), db_path, table)
    finally:
        conn.close()


def run(csv_path: str, db_path: str, table: str = "data") -> None:
    rows = extract(csv_path)
    rows = transform(rows)
    load(rows, db_path, table)
    logger.info("ETL complete")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CSV to SQLite ETL job")
    parser.add_argument("csv_path", help="Path to input CSV file")
    parser.add_argument("db_path", help="Path to output SQLite database")
    parser.add_argument("--table", default="data", help="Target table name (default: data)")
    args = parser.parse_args()

    run(args.csv_path, args.db_path, args.table)
