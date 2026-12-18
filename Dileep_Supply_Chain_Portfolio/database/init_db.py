from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.db import get_connection

schema_file = ROOT / "database" / "schema.sql"

def main():
    sql = schema_file.read_text(encoding="utf-8")
    with get_connection() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql)
    print("Database schema and reporting views created successfully.")

if __name__ == "__main__":
    main()
