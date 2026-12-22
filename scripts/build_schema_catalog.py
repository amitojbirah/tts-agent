# Run from the repo root:  python -m scripts.build_schema_catalog [spider_dir]
"""Write data/schema_catalog.json: one entry per table (Spider dev DBs + Postgres service_requests).

Read-only everywhere: Spider files are opened with mode=ro, Postgres in a read-only
transaction with SELECTs only.
"""
import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import psycopg

from app.settings import DATABASE_URL, SPIDER_DIR

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "schema_catalog.json"
PG_TABLE = "service_requests"


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


# ---------- Spider (SQLite, read-only) ----------

def spider_db_ids(spider_dir: Path) -> list[str]:
    # Same discovery as spider_dev_dbs.py main().
    dev_json = spider_dir / "dev.json"
    if not dev_json.exists():
        sys.exit(f"Not found: {dev_json}")
    with open(dev_json, encoding="utf-8") as f:
        return sorted({q["db_id"] for q in json.load(f)})


def sqlite_tables(conn: sqlite3.Connection, db_id: str) -> list[dict]:
    names = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    entries = {}
    for t in names:
        info = conn.execute(f"PRAGMA table_info({quote(t)})").fetchall()  # cid,name,type,notnull,dflt,pk
        entries[t] = {
            "db_id": db_id,
            "source": "spider_dev",
            "table": t,
            "columns": [{"name": r[1], "type": r[2]} for r in info],
            "primary_key": [r[1] for r in sorted((r for r in info if r[5] > 0), key=lambda r: r[5])],
            "foreign_keys": [],
        }
    for t in names:
        # rows: id, seq, table, from, to, ...; group by id, order by seq (composite FKs)
        groups: dict[int, list] = {}
        for r in conn.execute(f"PRAGMA foreign_key_list({quote(t)})").fetchall():
            groups.setdefault(r[0], []).append(r)
        for rows in groups.values():
            rows.sort(key=lambda r: r[1])
            ref_table = rows[0][2]
            ref_cols = [r[4] for r in rows]
            if any(c is None for c in ref_cols):  # FK implicitly targets the parent's PK
                ref_cols = entries[ref_table]["primary_key"] if ref_table in entries else []
            entries[t]["foreign_keys"].append(
                {"columns": [r[3] for r in rows], "ref_table": ref_table, "ref_columns": ref_cols}
            )
    return list(entries.values())


def collect_spider(spider_dir: Path) -> list[dict]:
    out = []
    for db_id in spider_db_ids(spider_dir):
        db_path = spider_dir / "database" / db_id / f"{db_id}.sqlite"
        if not db_path.exists():
            sys.exit(f"Missing Spider database file: {db_path}")
        with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as conn:
            out.extend(sqlite_tables(conn, db_id))
    return out


# ---------- Postgres (read-only) ----------

COLUMNS_SQL = """
SELECT column_name, data_type FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position
"""

PK_SQL = """
SELECT a.attname
FROM pg_constraint c
JOIN pg_class t ON t.oid = c.conrelid
JOIN pg_namespace n ON n.oid = t.relnamespace
CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord)
JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
WHERE n.nspname = 'public' AND t.relname = %s AND c.contype = 'p'
ORDER BY k.ord
"""

FK_SQL = """
SELECT c.conname, ft.relname, a.attname, fa.attname
FROM pg_constraint c
JOIN pg_class t ON t.oid = c.conrelid
JOIN pg_namespace n ON n.oid = t.relnamespace
JOIN pg_class ft ON ft.oid = c.confrelid
CROSS JOIN LATERAL unnest(c.conkey, c.confkey) WITH ORDINALITY AS k(attnum, fattnum, ord)
JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
JOIN pg_attribute fa ON fa.attrelid = ft.oid AND fa.attnum = k.fattnum
WHERE n.nspname = 'public' AND t.relname = %s AND c.contype = 'f'
ORDER BY c.conname, k.ord
"""


def collect_postgres() -> list[dict]:
    with psycopg.connect(DATABASE_URL) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(COLUMNS_SQL, (PG_TABLE,))
            columns = [{"name": n, "type": t} for n, t in cur.fetchall()]
            if not columns:
                sys.exit(f"Table {PG_TABLE} not found: run python -m scripts.load_toy_data first")
            cur.execute(PK_SQL, (PG_TABLE,))
            pk = [r[0] for r in cur.fetchall()]
            cur.execute(FK_SQL, (PG_TABLE,))
            fks: dict[str, dict] = {}
            for conname, ref_table, col, ref_col in cur.fetchall():
                fk = fks.setdefault(conname, {"columns": [], "ref_table": ref_table, "ref_columns": []})
                fk["columns"].append(col)
                fk["ref_columns"].append(ref_col)
            cur.execute("SELECT current_database()")
            db_id = cur.fetchone()[0]
    return [{
        "db_id": db_id,
        "source": "postgres",
        "table": PG_TABLE,
        "columns": columns,
        "primary_key": pk,
        "foreign_keys": list(fks.values()),
    }]


def main() -> None:
    spider_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else SPIDER_DIR
    entries = collect_spider(spider_dir) + collect_postgres()
    entries.sort(key=lambda e: (e["source"], e["db_id"], e["table"]))

    # Written only after everything was collected, so a failure never leaves a partial file.
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    for source, n in sorted(Counter(e["source"] for e in entries).items()):
        print(f"{source}: {n} tables")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
