"""Copy a loaded source table into the common tables, keeping every earlier version."""

from psycopg import sql

from .holders import looks_like_company, normalize, split_holders
from .mapping import GROUND, STATUS, TENURES, Tenure

MAX_DROP = 0.10  # refuse to publish if more than 10% of listed records vanish: probably a partial download

# Repair huge shapes one polygon at a time: a single Quebec record can hold millions of points and exhaust memory.
CLEAN = """CASE WHEN ST_IsValid(g) THEN ST_Multi(g) WHEN ST_NPoints(g) < 100000 THEN ST_Multi(ST_CollectionExtract(ST_MakeValid(g), 3))
  ELSE (SELECT ST_Multi(ST_CollectionExtract(ST_Collect(CASE WHEN ST_IsValid(d.geom) THEN d.geom ELSE ST_MakeValid(d.geom) END), 3)) FROM ST_Dump(g) d) END"""
HELD = """LEFT JOIN LATERAL (SELECT EXISTS (SELECT 1 FROM core.tenure_versions v JOIN core.tenures t ON t.id = v.tenure_id
  WHERE v.valid_to IS NULL AND t.unlisted_at IS NULL AND t.jurisdiction = 'ON' AND v.status NOT IN ('ended')
  AND v.geom && ST_PointOnSurface(r.geom) AND ST_Intersects(v.geom, ST_PointOnSurface(r.geom)))
  AND r.cell_status_code = 'U' AS held) h ON true"""
# Quebec's "available" file ignores its own restrictions layer, so check each parcel's centre against it.
CLOSED = """LEFT JOIN LATERAL (SELECT z.reason FROM core.restricted_pieces z WHERE z.jurisdiction = 'QC'
  AND z.geom && ST_Transform(ST_PointOnSurface(r.geom), 4326) AND ST_Intersects(z.geom, ST_Transform(ST_PointOnSurface(r.geom), 4326))
  ORDER BY z.reason LIMIT 1) z ON true"""
OVERLAYS = {"on_grid": HELD, "qc_available_land": CLOSED}


def publish(conn, dataset: str, jur: str, run_id: int) -> str:
    with conn.transaction():
        conn.execute("SET LOCAL work_mem = '256MB'")
        if dataset in TENURES:
            out = publish_tenures(conn, dataset, jur, run_id, TENURES[dataset])
        elif dataset in GROUND:
            out = publish_ground(conn, dataset, jur, run_id)
        else:
            out = "source table only"
        conn.execute("UPDATE core.ingestion_runs SET status = 'published', finished_at = now(), error = NULL WHERE id = %s", [run_id])
    return out


def staged(conn, dataset, select, run_id) -> tuple[int, int, int]:
    """Build temp table `n` with one row per official ID. Shapes that share an ID are merged."""
    conn.execute(f"CREATE TEMP TABLE s ON COMMIT DROP AS {select}")
    conn.execute("INSERT INTO core.geometry_repairs SELECT %s, coalesce(official_id, '?'), ST_IsValidReason(g) FROM s WHERE NOT ST_IsValid(g)", [run_id])
    rows, ids, blank = conn.execute("SELECT count(*), count(DISTINCT official_id), count(*) FILTER (WHERE coalesce(official_id, '') = '') FROM s").fetchone()
    if rows == ids:
        conn.execute(f"CREATE TEMP TABLE n ON COMMIT DROP AS SELECT s.*, {CLEAN} AS geom FROM s")
    else:
        conn.execute(f"""CREATE TEMP TABLE n ON COMMIT DROP AS
          SELECT f.*, m.geom FROM (SELECT DISTINCT ON (official_id) * FROM s WHERE coalesce(official_id, '') <> '' ORDER BY official_id, listing) f
          JOIN (SELECT official_id, CASE WHEN count(*) = 1 THEN (array_agg(p))[1] ELSE ST_Multi(ST_CollectionExtract(ST_Union(p), 3)) END AS geom
                FROM (SELECT official_id, {CLEAN} AS p FROM s) q GROUP BY 1) m USING (official_id)""")
    outside = conn.execute("SELECT count(*) FROM n WHERE NOT geom && ST_MakeEnvelope(-145, 40, -45, 85, 4326)").fetchone()[0]
    if outside > max(5, ids * 0.001):
        raise RuntimeError(f"{outside:,} shapes fall outside Canada: wrong coordinate system?")
    return rows, ids, blank


def guard(before: int, kept: int) -> None:
    if before and before - kept > max(20, before * MAX_DROP):
        raise RuntimeError(f"{before - kept:,} of {before:,} records vanished; not published")


def publish_tenures(conn, dataset, jur, run_id, m: Tenure) -> str:
    bad = conn.execute(f"SELECT DISTINCT {m.status_original} FROM src.{dataset} r {m.join} WHERE {m.status_original} IS NOT NULL AND NOT upper({m.status_original}) = ANY(%s)", [list(STATUS)]).fetchall() if m.status_original != "NULL" else []
    if bad:
        raise RuntimeError(f"status values with no mapping: {[b[0] for b in bad]}")
    status = " ".join(f"WHEN {sql.Literal(k).as_string(conn)} THEN '{v}'" for k, v in STATUS.items())
    rows, ids, blank = staged(conn, dataset, f"""SELECT ({m.id})::text AS official_id, {m.type} AS type, ({m.type_original})::text AS type_original, {m.mineral} AS mineral,
        CASE upper(({m.status_original})::text) {status} ELSE 'unknown' END AS status, ({m.status_original})::text AS status_original, ({m.name})::text AS name,
        ({m.issue})::date AS issue_date, ({m.due})::date AS due_date, ({m.end})::date AS end_date, ({m.area})::double precision AS area_ha_reported,
        ({m.work_dollars})::numeric AS work_dollars, ({m.work_required})::numeric AS work_required_dollars, ({m.work_filings})::int AS work_filings, ({m.work_note})::text AS work_note,
        ({m.holders})::text AS holders_original, ({m.holder_percent})::numeric AS holder_percent, coalesce(({m.holder_number})::text, '') AS holder_number,
        to_jsonb(r) - 'geom' AS attributes, r.ctid AS listing, ST_Force2D(ST_Transform(r.geom, 4326)) AS g FROM src.{dataset} r {m.join}""", run_id)
    conn.execute("""ALTER TABLE n ADD fingerprint text;
      UPDATE n SET fingerprint = md5(concat_ws('|', type, type_original, mineral, status_original, coalesce(name, '~'), coalesce(issue_date::text, '~'), coalesce(due_date::text, '~'),
        coalesce(end_date::text, '~'), area_ha_reported, work_dollars, work_required_dollars, work_filings, holders_original, holder_percent, md5(ST_AsBinary(ST_SnapToGrid(geom, 1e-7)))));
      CREATE INDEX ON n (official_id); ANALYZE n""")

    first = not conn.execute("SELECT EXISTS (SELECT 1 FROM core.tenures WHERE dataset = %s)", [dataset]).fetchone()[0]
    before, kept = conn.execute("SELECT count(*), count(n.official_id) FROM core.tenures t LEFT JOIN n USING (official_id) WHERE t.dataset = %s AND t.unlisted_at IS NULL", [dataset]).fetchone()
    guard(before, kept)
    p = {"d": dataset, "j": jur, "r": run_id, "log": not first}

    def change(kind, where, old="NULL::jsonb", new="NULL::jsonb"):
        conn.execute(f"""INSERT INTO core.changes (tenure_id, run_id, observed_at, kind, old, new)
          SELECT tenure_id, %(r)s, now(), '{kind}', {old}, {new} FROM c WHERE {where}""", p)

    # Records that left or came back.
    conn.execute("""WITH gone AS (UPDATE core.tenures t SET unlisted_at = now() WHERE dataset = %(d)s AND unlisted_at IS NULL AND NOT EXISTS (SELECT 1 FROM n WHERE n.official_id = t.official_id) RETURNING id)
      INSERT INTO core.changes (tenure_id, run_id, observed_at, kind) SELECT id, %(r)s, now(), 'no_longer_listed' FROM gone""", p)
    conn.execute("""WITH back AS (UPDATE core.tenures t SET unlisted_at = NULL FROM n WHERE t.dataset = %(d)s AND t.unlisted_at IS NOT NULL AND n.official_id = t.official_id RETURNING t.id)
      INSERT INTO core.changes (tenure_id, run_id, observed_at, kind) SELECT id, %(r)s, now(), 'relisted' FROM back""", p)
    # New records. The very first load is a baseline, not a list of changes.
    conn.execute("""WITH added AS (INSERT INTO core.tenures (dataset, jurisdiction, official_id, first_seen) SELECT %(d)s, %(j)s, official_id, now() FROM n
        ON CONFLICT (dataset, official_id) DO NOTHING RETURNING id)
      INSERT INTO core.changes (tenure_id, run_id, observed_at, kind) SELECT id, %(r)s, now(), 'new' FROM added WHERE %(log)s""", p)
    # Compare with the current version.
    conn.execute("""CREATE TEMP TABLE c ON COMMIT DROP AS SELECT t.id AS tenure_id, v.id AS old_id, n.*, v.holders_original AS o_holders, v.due_date AS o_due, v.status_original AS o_status, v.geom AS o_geom
      FROM n JOIN core.tenures t ON t.dataset = %(d)s AND t.official_id = n.official_id LEFT JOIN core.tenure_versions v ON v.tenure_id = t.id AND v.valid_to IS NULL
      WHERE v.fingerprint IS DISTINCT FROM n.fingerprint OR v.run_id = %(r)s""", p)
    # Re-mapping the same download is our correction, not a change at the registry: replace it without logging.
    conn.execute("""CREATE TEMP TABLE redo ON COMMIT DROP AS SELECT v.id FROM c JOIN core.tenure_versions v ON v.id = c.old_id WHERE v.run_id = %(r)s""", p)
    conn.execute("DELETE FROM core.ownership o USING redo WHERE o.tenure_version_id = redo.id")
    conn.execute("DELETE FROM core.tenure_versions v USING redo WHERE v.id = redo.id")
    conn.execute("UPDATE c SET old_id = NULL FROM redo WHERE c.old_id = redo.id")
    edited = "old_id IS NOT NULL AND "
    moved = "NOT ST_OrderingEquals(ST_SnapToGrid(geom, 1e-7), ST_SnapToGrid(o_geom, 1e-7))"
    change("renewed", edited + "due_date > o_due", "jsonb_build_object('due_date', o_due)", "jsonb_build_object('due_date', due_date)")
    change("transferred", edited + "holders_original IS DISTINCT FROM o_holders", "jsonb_build_object('holders', o_holders)", "jsonb_build_object('holders', holders_original)")
    change("status_changed", edited + "status_original IS DISTINCT FROM o_status", "jsonb_build_object('status', o_status)", "jsonb_build_object('status', status_original)")
    change("boundary_changed", edited + moved)
    change("other", edited + f"NOT coalesce(due_date > o_due, false) AND holders_original IS NOT DISTINCT FROM o_holders AND status_original IS NOT DISTINCT FROM o_status AND NOT {moved}")
    conn.execute("UPDATE core.tenure_versions v SET valid_to = now() FROM c WHERE v.id = c.old_id")
    conn.execute("""INSERT INTO core.tenure_versions (tenure_id, run_id, valid_from, type, type_original, mineral, status, status_original, name, issue_date, due_date, end_date,
        area_ha_reported, area_ha, work_dollars, work_required_dollars, work_filings, work_note, holders_original, geom, attributes, fingerprint)
      SELECT tenure_id, %(r)s, now(), type, type_original, mineral, status, status_original, name, issue_date, due_date, end_date,
        area_ha_reported, ST_Area(geom::geography) / 10000, work_dollars, work_required_dollars, work_filings, work_note, holders_original, geom, attributes, fingerprint FROM c""", p)
    changed = conn.execute("SELECT count(*) FROM c").fetchone()[0]

    # Owners: split each distinct text once.
    conn.execute("CREATE TEMP TABLE hp (txt text, name text, num text, pct numeric, norm text, company boolean) ON COMMIT DROP")
    texts = [t for (t,) in conn.execute("SELECT DISTINCT holders_original FROM c WHERE holders_original <> ''")]
    with conn.cursor() as cur, cur.copy("COPY hp FROM STDIN") as cp:
        for t in texts:
            for name, num, pct in split_holders(t, m.holder_format):
                if name:
                    cp.write_row([t, name, num, pct, normalize(name), looks_like_company(name)])
    conn.execute("""INSERT INTO core.holders (jurisdiction, name_original, name_normalized, source_holder_id, looks_like_company)
      SELECT DISTINCT %(j)s, hp.name, hp.norm, coalesce(nullif(hp.num, ''), c.holder_number), hp.company FROM c JOIN hp ON hp.txt = c.holders_original ON CONFLICT DO NOTHING""", p)
    conn.execute("""INSERT INTO core.ownership (tenure_version_id, holder_id, percent)
      SELECT v.id, h.id, sum(coalesce(hp.pct, c.holder_percent)) FROM c JOIN hp ON hp.txt = c.holders_original
      JOIN core.tenure_versions v ON v.tenure_id = c.tenure_id AND v.valid_to IS NULL
      JOIN core.holders h ON h.jurisdiction = %(j)s AND h.name_original = hp.name AND h.source_holder_id = coalesce(nullif(hp.num, ''), c.holder_number) GROUP BY 1, 2""", p)
    return f"{rows:,} rows, {ids:,} tenures, {blank} without ID, {changed:,} new versions, {before - kept} no longer listed"


def publish_ground(conn, dataset, jur, run_id) -> str:
    m = GROUND[dataset]
    join = OVERLAYS.get(dataset, "")
    rows, ids, blank = staged(conn, dataset, f"""SELECT ({m.id})::text AS official_id, {m.status} AS status, ({m.reason})::text AS reason, nullif(({m.reason_original})::text, '') AS reason_original,
        coalesce(nullif(({m.minerals})::text, ''), 'all') AS minerals, ({m.reopens})::timestamptz AS reopens_at, r.ctid AS listing,
        ST_Force2D(ST_Transform(r.geom, 4326)) AS g FROM src.{dataset} r {join} WHERE {m.where}""", run_id)
    conn.execute("CREATE INDEX ON n (official_id); ANALYZE n")
    before, kept = conn.execute("SELECT count(*), count(n.official_id) FROM core.ground_status t LEFT JOIN n USING (official_id) WHERE t.dataset = %s AND t.valid_to IS NULL", [dataset]).fetchone()
    # Short notice lists (reopening, lapsed) empty out normally, so only guard the large layers.
    if before > 1000:
        guard(before, kept)
    p = {"d": dataset, "j": jur, "r": run_id}
    fp = "md5(concat_ws('|', n.status, n.reason, n.reason_original, n.minerals, coalesce(n.reopens_at::text, '~'), md5(ST_AsBinary(ST_SnapToGrid(n.geom, 1e-7)))))"
    conn.execute(f"""DELETE FROM core.ground_status g WHERE g.dataset = %(d)s AND g.valid_to IS NULL AND g.run_id = %(r)s
      AND NOT EXISTS (SELECT 1 FROM n WHERE n.official_id = g.official_id AND {fp} = g.fingerprint)""", p)
    conn.execute(f"""UPDATE core.ground_status g SET valid_to = now() WHERE g.dataset = %(d)s AND g.valid_to IS NULL
      AND NOT EXISTS (SELECT 1 FROM n WHERE n.official_id = g.official_id AND {fp} = g.fingerprint)""", p)
    done = conn.execute(f"""INSERT INTO core.ground_status (dataset, jurisdiction, official_id, run_id, valid_from, status, reason, reason_original, minerals, reopens_at, area_ha, geom, fingerprint)
      SELECT %(d)s, %(j)s, n.official_id, %(r)s, now(), n.status, n.reason, n.reason_original, n.minerals, n.reopens_at, ST_Area(n.geom::geography) / 10000, n.geom, {fp}
      FROM n LEFT JOIN core.ground_status g ON g.dataset = %(d)s AND g.official_id = n.official_id AND g.valid_to IS NULL WHERE g.id IS NULL""", p).rowcount
    return f"{rows:,} rows, {ids:,} areas, {blank} without ID, {done:,} new versions"
