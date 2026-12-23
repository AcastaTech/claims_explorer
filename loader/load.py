"""Download a dataset, keep the original in Cloud Storage, and load it into its own src table."""

import gzip
import hashlib
import io
import json
import re
import tempfile
import time
import zipfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pyogrio
import shapely
from psycopg import sql
from shapely.geometry import shape

from .sources import Dataset

PAUSE_S = 0.3
STAFF_COLUMN = re.compile(r"USER_?ID|^(UPDATE|ENTRY)_USER?$|^created_us$|^last_edite$", re.I)  # registry staff logins: not loaded
ESRI_TYPES = {
    "esriFieldTypeOID": "bigint", "esriFieldTypeInteger": "bigint", "esriFieldTypeSmallInteger": "bigint",
    "esriFieldTypeDouble": "double precision", "esriFieldTypeSingle": "double precision", "esriFieldTypeDate": "timestamptz",
}
WFS_TYPES = {"decimal": "numeric", "int": "bigint", "integer": "bigint", "long": "bigint", "double": "double precision", "date": "date"}


def column_name(name: str) -> str:
    return re.sub(r"\W+", "_", name).strip("_").lower()


class Http:
    def __init__(self) -> None:
        self.c = httpx.Client(timeout=120, follow_redirects=True, headers={"User-Agent": "tenure-data-loader/0.1"})

    def get(self, url: str, attempts: int = 6, **params) -> bytes:
        for attempt in range(attempts):
            time.sleep(PAUSE_S if attempt == 0 else min(60, 3 * 2**attempt))
            try:
                r = self.c.get(url, params=params or None)
                r.raise_for_status()
                if r.content[:200].lstrip().startswith((b'{"error"', b'{"status":"error"')):
                    raise httpx.HTTPError(r.text[:200])
                return r.content
            except httpx.HTTPError as e:
                error = e
        raise RuntimeError(f"{url}: {error}")

    def download(self, url: str, path: Path) -> None:
        """Save a large file, continuing where it stopped if the connection drops."""
        version = None
        for attempt in range(8):
            time.sleep(0 if attempt == 0 else min(60, 5 * 2**attempt))
            have = path.stat().st_size if path.exists() else 0
            headers = {"Range": f"bytes={have}-", "If-Range": version} if have and version else {}
            try:
                with self.c.stream("GET", url, headers=headers) as r:
                    r.raise_for_status()
                    version = r.headers.get("last-modified")
                    # 206 means the server is continuing; anything else is the whole file again.
                    with path.open("ab" if r.status_code == 206 else "wb") as f:
                        for chunk in r.iter_bytes():  # unbuffered, so a drop loses nothing
                            f.write(chunk)
                return
            except httpx.HTTPError as e:
                print(f"download stopped at {path.stat().st_size if path.exists() else 0:,} bytes, retrying: {e}", flush=True)
                error = e
        raise RuntimeError(f"{url}: {error}")


def value(v, pg_type: str):
    if v is None:
        return None
    if pg_type == "timestamptz" and isinstance(v, int | float):
        try:
            return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=v)
        except OverflowError:
            return None
    if pg_type == "date" and isinstance(v, str):
        return v.rstrip("Z") or None
    if pg_type == "text":
        return str(v).replace("\x00", "")
    return v


class Loader:
    def __init__(self, conn, bucket) -> None:
        self.conn, self.bucket, self.http = conn, bucket, Http()

    def run(self, d: Dataset) -> int:
        """Load one dataset and return its run ID. The old table stays in place if anything fails."""
        run_id = self.conn.execute("INSERT INTO core.ingestion_runs (dataset) VALUES (%s) RETURNING id", [d.name]).fetchone()[0]
        self.conn.commit()
        self.prefix = f"raw/{d.name}/{datetime.now(UTC):%Y%m%dT%H%M%SZ}-run{run_id}"
        self.sha, self.files = hashlib.sha256(), []
        try:
            columns, expected, batches = {"arcgis": self.arcgis, "wfs": self.wfs, "zip": self.zip}[d.kind](d)
            rows = self.copy(d, columns, batches)
            # Live services gain and lose a few rows while we read them.
            if abs(rows - expected) > max(5, expected * 0.005):
                raise RuntimeError(f"incomplete download: got {rows:,} of {expected:,} rows")
            source_date = None
            if d.date_column:
                source_date = self.conn.execute(sql.SQL("SELECT max({}) FROM src.{}").format(sql.Identifier(d.date_column), sql.Identifier(f"{d.name}__new"))).fetchone()[0]
            manifest = {"dataset": d.name, "url": d.url, "retrieved_at": datetime.now(UTC).isoformat(), "rows": rows, "expected": expected, "sha256": self.sha.hexdigest(), "source_date": source_date, "files": self.files}
            self.store("manifest.json", json.dumps(manifest, indent=1).encode())
            t, new = sql.Identifier(d.name), sql.Identifier(f"{d.name}__new")
            self.conn.execute(sql.SQL("DROP TABLE IF EXISTS src.{t}; ALTER TABLE src.{n} RENAME TO {t}").format(t=t, n=new))
            self.conn.execute(
                "UPDATE core.ingestion_runs SET status='fetched', finished_at=now(), expected_rows=%s, rows=%s, raw_uri=%s, sha256=%s, source_date=%s WHERE id=%s",
                [expected, rows, f"gs://{self.bucket.name}/{self.prefix}", self.sha.hexdigest(), source_date, run_id],
            )
            self.conn.commit()
        except Exception as e:
            if self.conn.broken:
                raise
            self.conn.rollback()
            self.conn.execute("UPDATE core.ingestion_runs SET status='failed', finished_at=now(), error=%s WHERE id=%s", [str(e)[:2000], run_id])
            self.conn.commit()
            raise
        return run_id

    def store(self, name: str, body: bytes) -> None:
        self.bucket.blob(f"{self.prefix}/{name}").upload_from_string(body, timeout=300)

    def keep(self, name: str, body: bytes, **meta) -> None:
        """Save one response exactly as received (compressed) and add it to the checksum."""
        self.sha.update(body)
        self.files.append({"name": name, "sha256": hashlib.sha256(body).hexdigest(), **meta})
        self.store(name, gzip.compress(body, 5))

    def copy(self, d: Dataset, columns: dict[str, str], batches) -> int:
        new = sql.Identifier(f"{d.name}__new")
        cols = sql.SQL(", ").join(sql.SQL("{} {}").format(sql.Identifier(c), sql.SQL(t)) for c, t in columns.items())
        self.conn.execute(sql.SQL("DROP TABLE IF EXISTS src.{n}; CREATE TABLE src.{n} ({c}, geom geometry)").format(n=new, c=cols))
        names = sql.SQL(", ").join(map(sql.Identifier, [*columns, "geom"]))
        rows = 0
        with self.conn.cursor() as cur, cur.copy(sql.SQL("COPY src.{} ({}) FROM STDIN").format(new, names)) as cp:
            for batch in batches:
                for row in batch:
                    cp.write_row(row)
                    rows += 1
        return rows

    # --- one reader per kind of source; each returns (columns, expected rows, batches of rows) ---

    def arcgis(self, d: Dataset):
        info = json.loads(self.http.get(d.url, f="json"))
        fields = [f for f in info["fields"] if f["type"] != "esriFieldTypeGeometry" and not STAFF_COLUMN.search(f["name"])]
        columns = {column_name(f["name"]): ESRI_TYPES.get(f["type"], "text") for f in fields}
        page_size = min(info.get("maxRecordCount") or 1000, 2000)
        expected = json.loads(self.http.get(f"{d.url}/query", where="1=1", returnCountOnly="true", f="json"))["count"]

        def batches():
            last, n, size = -1, 0, page_size
            while True:  # page by ID, not offset: quicker, and safe if rows change while we read
                try:
                    body = self.http.get(f"{d.url}/query", attempts=2 if size > 1 else 6, where=f"OBJECTID>{last}", orderByFields="OBJECTID", resultRecordCount=size, outFields="*", outSR=4326, geometryPrecision=7, f="geojson")
                except RuntimeError:
                    if size == 1:
                        raise
                    size = max(1, size // 5)  # very detailed shapes: ask for fewer at a time
                    print(f"{d.name}: server struggled, now asking for {size} at a time", flush=True)
                    continue
                size = min(page_size, size * 2)
                feats = json.loads(body)["features"]
                if not feats:
                    return
                n += 1
                self.keep(f"page-{n:05d}.geojson.gz", body)
                if n % 100 == 0:
                    print(f"{d.name}: page {n} of about {expected // page_size + 1:,}", flush=True)
                yield self.features(feats, [(f["name"], ESRI_TYPES.get(f["type"], "text")) for f in fields])
                last = max(f["properties"]["OBJECTID"] for f in feats)

        return columns, expected, batches()

    def wfs(self, d: Dataset):
        type_name = d.url.rsplit("/", 1)[1]
        base = dict(service="WFS", version="2.0.0", typeName=type_name)
        xsd = self.http.get(f"{d.url}/ows", **base, request="DescribeFeatureType").decode()
        found = [(re.search(r'\bname="(\w+)"', e)[1], re.search(r'\btype="(\w+):(\w+)"', e)) for e in re.findall(r"<xsd:element [^>]*minOccurs[^>]*>", xsd)]
        fields = [(n, WFS_TYPES.get(t[2], "text")) for n, t in found if t[1] != "gml" and not STAFF_COLUMN.search(n)]
        expected = int(re.search(r'numberMatched="(\d+)"', self.http.get(f"{d.url}/ows", **base, request="GetFeature", resultType="hits").decode())[1])

        def batches():
            for n, start in enumerate(range(0, expected, 5000), 1):
                body = self.http.get(f"{d.url}/ows", **base, request="GetFeature", count=5000, startIndex=start, sortBy="OBJECTID", srsName="EPSG:4326", outputFormat="application/json")
                self.keep(f"page-{n:05d}.geojson.gz", body)
                yield self.features(json.loads(body)["features"], fields)

        return {column_name(n): t for n, t in fields}, expected, batches()

    @staticmethod
    def features(feats, fields):
        for f in feats:
            p, g = f["properties"], f["geometry"]
            geom = shapely.to_wkb(shapely.set_srid(shape(g), 4326), hex=True, include_srid=True) if g else None
            yield [value(p.get(n), t) for n, t in fields] + [geom]

    def zip(self, d: Dataset):
        tmp = Path(tempfile.mkdtemp())
        path = tmp / "source.zip"
        self.http.download(d.url, path)
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                self.sha.update(chunk)
        self.files.append({"name": "source.zip", "sha256": self.sha.hexdigest()})
        self.bucket.blob(f"{self.prefix}/source.zip").upload_from_filename(path, timeout=600)

        src = f"/vsizip/{path}"
        with zipfile.ZipFile(path) as z:
            exe = next((n for n in z.namelist() if n.lower().endswith(".exe")), None)
            if exe:  # Nova Scotia: a self-extracting EXE. Read it as an archive; never run it.
                inner = zipfile.ZipFile(io.BytesIO(z.read(exe)))
                if any(not (tmp / n).resolve().is_relative_to(tmp.resolve()) for n in inner.namelist()):
                    raise ValueError("unsafe path in archive")
                inner.extractall(tmp)
                src = str(next(p for p in tmp.rglob("*mineral_rights_dp.gdb")))
        layer = d.layer or pyogrio.list_layers(src)[0][0]
        info = pyogrio.read_info(src, layer=layer)
        srid = {"EPSG:4269": 4269, "EPSG:2961": 2961}.get(info["crs"])
        if not srid:
            raise ValueError(f"unexpected coordinate system: {str(info['crs'])[:80]}")
        keep = [n for n in info["fields"] if not STAFF_COLUMN.search(n)]

        def pg_type(n):
            t = str(info["dtypes"][list(info["fields"]).index(n)])
            return "date" if t.startswith("datetime") else "bigint" if t.startswith("int") else "double precision" if t.startswith("float") else "text"

        types = {n: pg_type(n) for n in keep}

        def batches():
            with pyogrio.open_arrow(src, layer=layer, columns=keep, batch_size=20000, use_pyarrow=True) as (meta, reader):
                gname = meta["geometry_name"] or "wkb_geometry"
                for batch in reader:
                    # DBF text is cut at 254 bytes, sometimes inside an accented letter, so decode leniently.
                    data = [
                        [v if v is None else v.decode("utf-8", "ignore") for v in batch.column(n).cast("binary").to_pylist()] if types[n] == "text" else batch.column(n).to_pylist()
                        for n in keep
                    ]
                    geoms = shapely.to_wkb(shapely.set_srid(shapely.from_wkb(batch.column(gname).to_pylist()), srid), hex=True, include_srid=True)
                    yield ([*(self.arrow(v, types[n]) for v, n in zip(vals, keep)), g] for *vals, g in zip(*data, geoms))

        return {column_name(n): types[n] for n in keep}, info["features"], batches()

    @staticmethod
    def arrow(v, t):
        if isinstance(v, datetime) and t == "date":
            return v.date()
        return v if v is None or isinstance(v, date) else value(v, t)
