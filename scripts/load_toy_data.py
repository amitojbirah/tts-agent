# Run from the repo root:  python -m scripts.load_toy_data
"""Load toy-data.csv into the Postgres `service_requests` table.

Safe to run twice: the table is truncated and reloaded inside one transaction.
"""
from pathlib import Path

import pandas as pd
import psycopg

from app.settings import DATABASE_URL

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "toy-data.csv"

COLUMNS = {
    "Service Request Description": "service_request_description",
    "Department": "department",
    "Block/Address": "block_address",
    "Street": "street",
    "Ward": "ward",
    "Method Received": "method_received",
    "Created Date": "created_date",
}

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS service_requests (
    id                          BIGSERIAL PRIMARY KEY,
    service_request_description TEXT,
    department                  TEXT,
    block_address               TEXT,
    street                      TEXT,
    ward                        TEXT,
    method_received             TEXT,
    created_date                TIMESTAMP
)
"""


def read_csv() -> pd.DataFrame:
    # dtype=str keeps values like "9##" exactly as written; keep_default_na=False
    # stops pandas turning text such as "NA" into NULL.
    df = pd.read_csv(CSV_PATH, dtype=str, keep_default_na=False)
    df = df.rename(columns=COLUMNS)[list(COLUMNS.values())]
    # Raises on any value that doesn't match, so bad dates are never silently dropped.
    df["created_date"] = pd.to_datetime(df["created_date"], format="%b %d, %Y %I:%M:%S %p")
    return df


def main() -> None:
    df = read_csv()
    print(f"NULL created_date values after parsing: {df['created_date'].isna().sum()}")
    cols = ", ".join(df.columns)
    with psycopg.connect(DATABASE_URL) as conn:  # commits on success, rolls back on error
        with conn.cursor() as cur:
            cur.execute(CREATE_SQL)
            cur.execute("TRUNCATE service_requests RESTART IDENTITY")
            with cur.copy(f"COPY service_requests ({cols}) FROM STDIN") as copy:
                for row in df.itertuples(index=False, name=None):
                    copy.write_row([
                        None if pd.isna(v) else v.to_pydatetime() if isinstance(v, pd.Timestamp) else v
                        for v in row
                    ])
            cur.execute("SELECT count(*) FROM service_requests")
            print(f"Loaded {cur.fetchone()[0]} rows into service_requests")


if __name__ == "__main__":
    main()
