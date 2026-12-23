"""python -m loader init                    create or update the common tables (run with no loads in progress)
python -m loader refresh                 rebuild core.restricted_pieces
python -m loader load on_claims qc ...   download, load and publish datasets or whole jurisdictions
python -m loader publish on_claims ...   re-run only the mapping on data already loaded
"""

import os
import sys
import time
import traceback
from pathlib import Path

import psycopg
from google.cloud import storage

from .load import Loader
from .mapping import GROUND, TENURES
from .publish import publish
from .sources import DATASETS, JURISDICTIONS


def not_published(name: str) -> list[str]:
    m = TENURES.get(name)
    return [f for f in ("status_original", "issue", "due", "holders", "work_dollars", "work_filings") if m and getattr(m, f) == "NULL"]


def init(conn) -> None:
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(1)")  # jobs start together; set up one at a time
        conn.execute(Path(__file__).with_name("schema.sql").read_text())
        for code, row in JURISDICTIONS.items():
            conn.execute("""INSERT INTO core.jurisdictions (code, name, cleared_to_publish, licence, note) VALUES (%s, %s, %s, %s, %s)
              ON CONFLICT (code) DO UPDATE SET name = excluded.name, cleared_to_publish = excluded.cleared_to_publish, licence = excluded.licence, note = excluded.note""", [code, *row])
        for d in DATASETS:
            conn.execute("""INSERT INTO core.datasets VALUES (%s, %s, %s, %s) ON CONFLICT (name) DO UPDATE SET url = excluded.url, not_published = excluded.not_published""",
                         [d.name, d.jur, d.url, not_published(d.name)])


def connect():
    return psycopg.connect(host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", "5432"), dbname="claims", user="loader", password=os.environ["DB_PASSWORD"])


def main() -> int:
    command, *wanted = sys.argv[1:]
    wanted = {w for arg in wanted for w in arg.lower().split(",")}
    todo = [d for d in DATASETS if d.name in wanted or d.jur.lower() in wanted]
    unknown = wanted - {d.name for d in DATASETS} - {d.jur.lower() for d in DATASETS}
    if command not in ("init", "refresh", "load", "publish") or unknown or (not todo and command in ("load", "publish")):
        print(__doc__, unknown or "")
        return 2
    conn = connect()
    if command == "init" or not conn.execute("SELECT to_regclass('core.changes')").fetchone()[0]:
        init(conn)
    conn.commit()
    if command == "refresh":
        conn.execute("REFRESH MATERIALIZED VIEW core.restricted_pieces")
        conn.execute("ANALYZE core.restricted_pieces")
        conn.commit()
        print("OK   refresh", flush=True)
        return 0
    bucket = storage.Client().bucket(os.environ["RAW_BUCKET"])
    failed = []
    # Tenures first: Ontario's grid is compared with them.
    for d in sorted(todo, key=lambda d: (d.name in TENURES or d.name in GROUND, d.name in GROUND)):
        start = time.time()
        run_id = None
        try:
            if command == "load":
                run_id = Loader(conn, bucket).run(d)
            else:
                run_id = conn.execute("SELECT max(id) FROM core.ingestion_runs WHERE dataset = %s AND status IN ('fetched', 'published')", [d.name]).fetchone()[0]
            print(f"OK   {d.name}: {publish(conn, d.name, d.jur, run_id)} ({time.time() - start:.0f}s)", flush=True)
            conn.commit()
        except Exception as e:  # one bad dataset must not stop the others
            if conn.broken or conn.closed:  # the database restarted: carry on with a new connection
                time.sleep(30)
                conn = connect()
            conn.rollback()
            if run_id:
                conn.execute("UPDATE core.ingestion_runs SET error = %s WHERE id = %s", [str(e)[:2000], run_id])
                conn.commit()
            failed.append(d.name)
            print(f"FAIL {d.name}: {type(e).__name__}: {str(e)[:500]}", flush=True)
            traceback.print_exc(limit=-3)
    return 1 if failed else 0


sys.exit(main())
