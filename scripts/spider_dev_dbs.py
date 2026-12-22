# Run from the repo root:  python -m scripts.spider_dev_dbs [spider_dir]
"""Print each Spider dev database (found via dev.json) with its table count.

Read-only: nothing is copied or written.
"""
import json
import sqlite3
import sys
from pathlib import Path

from app.settings import SPIDER_DIR

COUNT_SQL = "SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"


def table_count(db_path: Path) -> int:
    # mode=ro so we can never modify the Spider files.
    with sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True) as conn:
        return conn.execute(COUNT_SQL).fetchone()[0]


def main() -> None:
    spider_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else SPIDER_DIR
    dev_json = spider_dir / "dev.json"
    if not dev_json.exists():
        sys.exit(f"Not found: {dev_json}")

    with open(dev_json, encoding="utf-8") as f:
        db_ids = sorted({q["db_id"] for q in json.load(f)})

    for db_id in db_ids:
        db_path = spider_dir / "database" / db_id / f"{db_id}.sqlite"
        count = table_count(db_path) if db_path.exists() else "MISSING"
        print(f"{db_id:<32}{count}")
    print(f"\n{len(db_ids)} dev databases")


if __name__ == "__main__":
    main()
