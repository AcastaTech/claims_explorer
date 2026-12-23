"""Private database explorer: random claim samples on a map, plus a read-only database inspector.

It shows owner names and jurisdictions that are not cleared to publish, so it must stay behind Google login (infra/explorer.sh).
The database user `explorer` can only read; that, not this code, is what stops the SQL box from changing data.
"""

import datetime as dt
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg import sql
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

SAMPLE = 1000
MAX_ROWS = 500
MAX_TEXT = 400

pool = ConnectionPool(
    kwargs=dict(host=os.environ.get("DB_HOST"), port=os.environ.get("DB_PORT", "5432"), dbname="claims", user="explorer", password=os.environ.get("DB_PASSWORD"), autocommit=True),
    min_size=1, max_size=4, timeout=20, open=False, check=ConnectionPool.check_connection)


@asynccontextmanager
async def lifespan(_):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Claims explorer", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.exception_handler(psycopg.errors.QueryCanceled)
def too_slow(_, __):
    return JSONResponse({"detail": "That took longer than 30 seconds, so it was stopped. Try narrowing it."}, 504)


class Filters(BaseModel):
    jurisdiction: list[str] = []
    type: list[str] = []
    mineral: list[str] = []
    status: list[str] = []
    due_from: dt.date | None = None
    due_to: dt.date | None = None
    held_min: float | None = Field(None, ge=0, le=500)
    held_max: float | None = Field(None, ge=0, le=500)
    area_min: float | None = Field(None, ge=0)
    area_max: float | None = Field(None, ge=0)
    holder: str | None = Field(None, max_length=200)


def conditions(f: Filters) -> tuple[list[str], list[str], dict]:
    """Return (conditions on always-present fields, conditions on dates, parameters).

    They are separate so we can say how many claims a date filter skipped because the registry gives no date.
    """
    base, dates = [], []
    for name in ("jurisdiction", "type", "mineral", "status"):
        if getattr(f, name):
            base.append(f"{name} = ANY(%({name})s)")
    if f.area_min is not None:
        base.append("area_ha >= %(area_min)s")
    if f.area_max is not None:
        base.append("area_ha <= %(area_max)s")
    if f.holder and f.holder.strip():
        base.append("strpos(lower(holders), lower(%(holder)s)) > 0")
    if f.due_from:
        dates.append("due_date >= %(due_from)s")
    if f.due_to:
        dates.append("due_date <= %(due_to)s")
    # Held for at least N years means issued on or before N years ago.
    if f.held_min is not None:
        dates.append("issue_date <= current_date - %(held_min)s * interval '1 year'")
    if f.held_max is not None:
        dates.append("issue_date >= current_date - %(held_max)s * interval '1 year'")
    params = f.model_dump()
    params["holder"] = (f.holder or "").strip()
    return base, dates, params


def missing_date(f: Filters) -> str:
    parts = (["due_date IS NULL"] if f.due_from or f.due_to else []) + (["issue_date IS NULL"] if f.held_min is not None or f.held_max is not None else [])
    return " OR ".join(parts) or "false"


@app.get("/api/options")
def options():
    with pool.connection() as conn:
        places = conn.execute("""SELECT j.code, j.name, coalesce(i.n, 0), coalesce(i.due, 0), coalesce(i.issued, 0), j.cleared_to_publish, j.note, r.at
          FROM core.jurisdictions j
          LEFT JOIN (SELECT jurisdiction, count(*) n, count(due_date) due, count(issue_date) issued FROM core.tenure_index GROUP BY 1) i ON i.jurisdiction = j.code
          LEFT JOIN (SELECT d.jurisdiction, max(finished_at) at FROM core.ingestion_runs r JOIN core.datasets d ON d.name = r.dataset WHERE r.status = 'published' GROUP BY 1) r ON r.jurisdiction = j.code
          ORDER BY 3 DESC, 2""").fetchall()
        lists = {c: [{"value": v, "count": n} for v, n in conn.execute(f"SELECT {c}, count(*) FROM core.tenure_index GROUP BY 1 ORDER BY 2 DESC")] for c in ("type", "mineral", "status")}
    return {"jurisdictions": [dict(zip(("code", "name", "count", "with_due", "with_issue", "cleared", "note", "loaded_at"), p)) for p in places], **lists}


@app.post("/api/sample")
def sample(f: Filters):
    base, dates, params = conditions(f)
    where = " AND ".join(base + dates) or "true"
    with pool.connection() as conn:
        total, skipped = conn.execute(f"SELECT count(*) FILTER (WHERE {' AND '.join(dates) or 'true'}), count(*) FILTER (WHERE {missing_date(f)}) FROM core.tenure_index WHERE {' AND '.join(base) or 'true'}", params).fetchone()
        rows = conn.execute(f"""WITH pick AS MATERIALIZED (SELECT * FROM core.tenure_index WHERE {where} ORDER BY random() LIMIT {SAMPLE})
          SELECT p.jurisdiction, p.dataset, p.official_id, p.name, p.type, p.mineral, p.status, v.status_original, p.issue_date, p.due_date, round(p.area_ha::numeric, 2)::float8, p.holders,
            ST_X(c.pt), ST_Y(c.pt),
            ST_AsGeoJSON(CASE WHEN ST_NPoints(v.geom) > 300 THEN ST_SimplifyPreserveTopology(v.geom, 0.0005) ELSE v.geom END, 5)
          FROM pick p JOIN core.tenure_versions v ON v.id = p.id
          CROSS JOIN LATERAL (SELECT CASE WHEN ST_IsEmpty(v.geom) THEN NULL ELSE ST_PointOnSurface(v.geom) END AS pt) c""", params).fetchall()
    keys = ("jurisdiction", "dataset", "official_id", "name", "type", "mineral", "status", "status_original", "issue_date", "due_date", "area_ha", "holders", "lon", "lat")
    return {"total": total, "skipped_no_date": skipped, "limit": SAMPLE,
            "claims": [{**dict(zip(keys, r)), "shape": json.loads(r[-1]) if r[-1] and r[12] is not None else None} for r in rows]}


def cell(v):
    """Make a database value safe and short enough to show in a table."""
    if v is None or isinstance(v, bool | int | float):
        return v if not isinstance(v, int) or abs(v) < 2**53 else str(v)
    text = json.dumps(v, ensure_ascii=False, default=str) if isinstance(v, dict | list) else str(v)
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + "…"


@app.get("/api/tables")
def tables():
    with pool.connection() as conn:
        rows = conn.execute("""SELECT n.nspname, c.relname, CASE c.relkind WHEN 'r' THEN 'table' WHEN 'v' THEN 'view' ELSE 'stored view' END,
            CASE WHEN c.relkind <> 'v' AND c.reltuples >= 0 THEN c.reltuples::bigint END, pg_total_relation_size(c.oid), d.jurisdiction
          FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace LEFT JOIN core.datasets d ON n.nspname = 'src' AND d.name = c.relname
          WHERE n.nspname IN ('core', 'src') AND c.relkind IN ('r', 'v', 'm') ORDER BY 1, 2""").fetchall()
        size = conn.execute("SELECT pg_database_size(current_database())").fetchone()[0]
    return {"database_bytes": size, "tables": [dict(zip(("schema", "name", "kind", "rows", "bytes", "jurisdiction"), r)) for r in rows]}


@app.get("/api/tables/{schema}/{name}")
def table(schema: str, name: str, offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0, limit: Annotated[int, Query(ge=1, le=MAX_ROWS)] = 50):
    with pool.connection() as conn:
        cols = conn.execute("""SELECT a.attname, format_type(a.atttypid, a.atttypmod) FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
          WHERE n.nspname = %s AND c.relname = %s AND n.nspname IN ('core', 'src') AND c.relkind IN ('r', 'v', 'm') AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum""", [schema, name]).fetchall()
        if not cols:
            raise HTTPException(404, "No such table")
        # Shapes are long binary values: show a short description instead.
        picks = [sql.SQL("CASE WHEN {c} IS NOT NULL THEN ST_GeometryType({c}) || ', ' || ST_NPoints({c}) || ' points' END").format(c=sql.Identifier(c)) if t.startswith("geometry") else sql.Identifier(c) for c, t in cols]
        rows = conn.execute(sql.SQL("SELECT {} FROM {} LIMIT {} OFFSET {}").format(sql.SQL(", ").join(picks), sql.Identifier(schema, name), sql.Literal(limit), sql.Literal(offset))).fetchall()
    return {"columns": [{"name": c, "type": t} for c, t in cols], "rows": [[cell(v) for v in r] for r in rows], "offset": offset, "limit": limit}


class Statement(BaseModel):
    query: str = Field(min_length=1, max_length=20_000)


@app.post("/api/sql")
def run_sql(s: Statement):
    query = s.query.strip().rstrip(";")
    try:
        # A cursor accepts only SELECT-style statements and stops us loading a huge result. Passing
        # parameters makes the database refuse several statements in one go.
        with pool.connection() as conn, conn.transaction(), conn.cursor(name="inspector") as cur:
            cur.execute(query.replace("%", "%%"), [])
            rows = cur.fetchmany(MAX_ROWS + 1)
            names = [c.name for c in cur.description or []]
    except psycopg.errors.QueryCanceled:
        raise
    except (psycopg.OperationalError, psycopg.InterfaceError):
        raise HTTPException(503, "The database is busy or restarting. Try again in a moment.") from None
    except psycopg.Error as e:
        raise HTTPException(400, str(e).split("\n")[0]) from None
    return {"columns": [{"name": n} for n in names], "rows": [[cell(v) for v in r] for r in rows[:MAX_ROWS]], "more": len(rows) > MAX_ROWS}


app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
