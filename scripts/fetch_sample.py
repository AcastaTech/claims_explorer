"""Fetch small audit samples from each tenure source (Phase 0).

    uv run python scripts/fetch_sample.py            # every source
    uv run python scripts/fetch_sample.py bc on      # some jurisdictions

Cleared sources are written to tests/fixtures/<jur>/ and committed. Sources with
unclear or restrictive terms go to samples_restricted/<jur>/, which git ignores.
Holder names and numbers are replaced with fake ones in both places. Unmodified
responses stay in data/raw_samples/ (ignored) so checksums can be verified.

Hosts run in parallel, but each host only ever sees one request at a time.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pyogrio

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS = ROOT / "data/downloads"
RAW = ROOT / "data/raw_samples"
SAMPLE_SIZE = 60
MAX_GEOMETRY_BYTES = 60_000  # leave out huge shapes so fixtures stay small
PAUSE_S = 0.5

# How each source writes its holders. `name` and `num` are replaced, the rest is kept.
HOLDER_FORMATS = {
    "whole": r"(?P<name>.+)",
    "colon_pct": r"(?P<name>.+?): \d+\.\d+%(?:[;,]\s+|$)",
    "paren_pct": r"(?P<name>.+?) \(\d+(?:\.\d+)?%\)(?:, |$)",
    "dash_pct": r"(?P<name>.+?) - \d+(?:\.\d+)?%(?:[;,]\s*|$)",
    "num_name": r"\((?P<num>\d+)\) (?P<name>.+?)(?:, (?=\(\d+\))|$)",
    "qc_list": r"(?P<name>.+?) \((?P<num>\d+)\) \d+(?:[.,]\d+)? % \([^)]*\)(?:[;,]?\s*|$)",
    "number": r"(?P<num>.+)",
}

# Staff IDs, free text and labels that can contain a person's name.
BLANK = re.compile(
    r"USER_?ID|_USE(R)?$|COMMENT|REQUESTOR|PROJECT_NAME|COMPANY|CNAME|CLAIM_NAME|CLAIM_LABEL"
    r"|WITHDRAWN_NAME|FULL_NAME|TIT_COM_LO|TIT_DES$|LANDDESC|^CON_NOM$",
    re.I,
)


@dataclass
class Source:
    jur: str
    name: str
    url: str
    licence: str
    cleared: bool  # terms allow us to keep a copy in the repo
    kind: str = "arcgis"  # arcgis | wfs | file
    by: str | None = None  # sample every value of this field, to catch odd statuses
    issue: str | None = None  # date field used as freshness evidence
    holders: dict[str, str] = field(default_factory=dict)  # column -> HOLDER_FORMATS key
    layer: str | None = None
    download: str | None = None


ON = "https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/MLAS/mlas_op/MapServer"
SK = "https://gis.saskatchewan.ca/arcgis/rest/services/Economy/Mineral_Tenure_Crown_Dispositions/MapServer"
NU = "https://geo.sac-isc.gc.ca/geomatics/rest/services/Donnees_Ouvertes-Open_Data"
YT = "https://mapservices.gov.yk.ca/arcgis/rest/services/GeoYukon/GY_Mining/MapServer"
NT = "https://www.apps.geomatics.gov.nt.ca/arcgis/rest/services/GNWT/Economy_LCC/MapServer"
MB = "https://rdmaps.gov.mb.ca/arcgis/rest/services/MapGallery/Mineral_Dispositions/MapServer"
NL = "https://dnrmaps.gov.nl.ca/arcgis/rest/services/GeoAtlas/Mineral_Lands/MapServer"
NB = "https://gis-erd-der.gnb.ca/server/rest/services/OpenData/Mineral_Claims/MapServer"
BC = "https://openmaps.gov.bc.ca/geo/pub/WHSE_MINERAL_TENURE."
QC = "https://diffusion.mern.gouv.qc.ca/Public/GESTIM/telechargements/Province_shape/"
NS = "https://novascotia.ca/natr/meb/data/exe/dp493v1gd.ZIP"

KP = "Crown copyright, King's Printer for Ontario (commercial use needs a licence)"
SKL = "Government of Saskatchewan Standard Unrestricted Use Data Licence 2.0"
QCL = "GESTIM digital data user agreement"

SOURCES = [
    Source("on", "claims", f"{ON}/1", KP, False, by="TENURE_STATUS_DESC", issue="ISSUE_DATE", holders={"HOLDER": "num_name"}),
    Source("on", "grid", f"{ON}/0", KP, False, by="CELL_REASON_CODE"),
    Source("on", "alienations", f"{ON}/11", KP, False, by="ALIENATION_CLASS"),
    Source("bc", "tenure", BC + "MTA_ACQUIRED_TENURE_SVW", "Open Government Licence - British Columbia", True, "wfs", by="TITLE_TYPE_DESCRIPTION", issue="ISSUE_DATE", holders={"OWNER_NAME": "whole", "CLIENT_NUMBER_ID": "number"}),
    Source("bc", "reserves", BC + "MTA_SITE_SP", "Open Government Licence - British Columbia", True, "wfs", by="MTA_SITE_ORDER_RESTR_DESC", holders={"CLIENT_NUMBER_ID": "number"}),
    Source("qc", "active_titles", QC + "TITRES_ACTIFS_ACTIVE_TITLES.zip", QCL, True, "file", by="STI_DES_AN", issue="TIT_DAT_EM", download="qc_active_titles.zip", holders={"DET_NOM": "whole", "DET_NO": "number", "DET_LIST": "qc_list", "DET_NUMER": "number"}),
    Source("qc", "pending", QC + "TITRES%20DEMANDE_TITLES%20PENDING_ALL.zip", QCL, True, "file", by="TPO_DES_AN", download="qc_pending.zip"),
    Source("qc", "available_land", QC + "TERRAIN%20OUVERT_AVAILABLE%20LAND_ALL.zip", QCL, True, "file", by="TPO_DES_AN", download="qc_available_land.zip"),
    Source("qc", "restrictions", QC + "AUTRES.zip", QCL, True, "file", by="CON_DES_AN", download="qc_autres.zip", layer="CONTRAINTES"),
    Source("yt", "quartz_claims", f"{YT}/36", "Open Government Licence - Yukon", True, by="TENURE_STATUS", issue="RECORDED_DATE", holders={"OWNER_NAME": "dash_pct"}),
    Source("yt", "placer_claims", f"{YT}/11", "Open Government Licence - Yukon", True, by="TENURE_STATUS", issue="RECORDED_DATE", holders={"OWNER_NAME": "dash_pct"}),
    Source("yt", "withdrawn", f"{YT}/54", "Open Government Licence - Yukon", True, by="WITHDRAWN_TYPE"),
    Source("nu", "claims", f"{NU}/Claim_minier_NU_Mineral_Claim/MapServer/0", "Open Government Licence - Canada", True, by="CLAIM_STAT", issue="ISSUE_DATE", holders={"OWNERS": "paren_pct"}),
    Source("nu", "leases", f"{NU}/Bail_minier_NU_Mining_Lease/MapServer/0", "Open Government Licence - Canada", True, by="LEASE_STAT", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("nu", "permits", f"{NU}/Permis_exploration_NU_Prospecting_Permit/MapServer/0", "Open Government Licence - Canada", True, by="PERMIT_STA", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("sk", "dispositions", f"{SK}/0", SKL, True, by="DISPOSIT_3", issue="EFFECTIVED", holders={"OWNERS": "colon_pct"}),
    Source("sk", "reopening", f"{SK}/2", SKL, True, by="ITEMSTATUS", holders={"HOLDERDESC": "colon_pct"}),
    Source("sk", "lapsed", f"{SK}/3", SKL, True, holders={"OWNERS": "colon_pct"}),
    Source("ns", "mineral_rights", NS, "Open Government Licence - Nova Scotia", True, "file", by="STATUS_DS", issue="ISSUE_DATE", download="ns_dp493v1gd.zip", layer="t493nsal_mineral_rights_dp", holders={"HOLDR_NAME": "whole"}),
    Source("nt", "active_claims", f"{NT}/1", "Open Government Licence - Northwest Territories", True, by="CLAIM_STAT", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("nt", "inactive_claims", f"{NT}/6", "Open Government Licence - Northwest Territories", True, by="CLAIM_STAT", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("nt", "leases", f"{NT}/2", "Open Government Licence - Northwest Territories", True, by="LEASE_STAT", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("nt", "permits", f"{NT}/3", "Open Government Licence - Northwest Territories", True, by="PERMIT_STA", issue="ISSUE_DT", holders={"OWNERS": "paren_pct"}),
    Source("mb", "claims", f"{MB}/1", "unconfirmed (OpenMB licence likely)", False, issue="RECORDED", holders={"HOLDER": "whole"}),
    Source("mb", "restricted", f"{MB}/21", "unconfirmed (OpenMB licence likely)", False),
    Source("nl", "staked_claims", f"{NL}/0", "GeoAtlas disclaimer: no digital copy to third parties", False, by="STATUS", issue="STAKEDATE", holders={"CLIENT_NAME": "whole"}),
    Source("nl", "cancelled_rights", f"{NL}/3", "GeoAtlas disclaimer: no digital copy to third parties", False, holders={"CLIENT_NAME": "whole"}),
    Source("nl", "gazetted_notices", f"{NL}/4", "GeoAtlas disclaimer: no digital copy to third parties", False, holders={"CLIENT_NAME": "whole"}),
    Source("nl", "mineral_tenure", f"{NL}/5", "GeoAtlas disclaimer: no digital copy to third parties", False, by="TYPEDESC"),
    # The live New Brunswick service was down during the audit. The portal copy is openly licensed but dates from 2020.
    Source("nb", "claims", f"{NB}/0", "Open Government Licence - New Brunswick on the portal; service metadata says not to distribute", False, by="TENURE_TYPE_CODE", issue="ENTRY_TIMESTAMP"),
    Source("nb", "claims_2020", "https://gnb.socrata.com/api/views/4m9f-xs5a/files/cbae0b4c-cee1-4f3f-b3d2-599b6db05586?download=true&filename=Mineral_ClaimsClaims_miniers.zip", "Open Government Licence - New Brunswick", True, "file", by="TENURE_TYP", issue="ENTRY_TIME", download="nb_claims_2020.zip"),
]


class Pseudonyms:
    """Same real value -> same fake value within a jurisdiction. The mapping is never saved."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        self.nums: dict[str, str] = {}

    def name(self, v: str) -> str:
        return self.names.setdefault(v.strip().casefold(), f"Holder {len(self.names) + 1:04d}")

    def num(self, v: str) -> str:
        return self.nums.setdefault(v.strip(), str(900001 + len(self.nums)))

    def holders(self, value: object, fmt: str) -> str | None:
        if value is None or value != value or not str(value).strip():
            return None
        text, out, pos = str(value).strip(), [], 0
        pattern = re.compile(HOLDER_FORMATS[fmt])
        while pos < len(text):
            m = pattern.match(text, pos)
            if not m or m.end() == pos:
                return self.name(text)  # unknown shape: hide the whole value
            last = pos
            for key, a, b in sorted(((k, *m.span(k)) for k in m.groupdict()), key=lambda span: span[1]):
                out += [text[last:a], self.name(text[a:b]) if key == "name" else self.num(text[a:b])]
                last = b
            out.append(text[last : m.end()])
            pos = m.end()
        return "".join(out)


class Client:
    def __init__(self) -> None:
        self.http = httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "tenure-data-audit/0.1"})

    def get(self, url: str, **params) -> bytes:
        for attempt in range(3):
            time.sleep(PAUSE_S * (1 + 4 * attempt))
            try:
                r = self.http.get(url, params=params or None)
                r.raise_for_status()
                if r.content[:200].lstrip().startswith((b'{"error"', b'{"status":"error"')):
                    raise httpx.HTTPError(r.text[:200])
                return r.content
            except httpx.HTTPError as e:
                error = e
        raise RuntimeError(f"{url}: {error}")


def per_group(n_groups: int) -> int:
    return max(2, SAMPLE_SIZE // max(1, n_groups))


def iso(v: object) -> str | None:
    """ArcGIS returns dates as milliseconds since 1970."""
    if isinstance(v, int | float):
        return (datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=v)).date().isoformat()
    return None if v is None else str(v)


def quote(v: object) -> str:
    return "'" + str(v).replace("'", "''") + "'"


def fetch_arcgis(c: Client, s: Source) -> tuple[list[dict], list[bytes], dict]:
    q = f"{s.url}/query"
    stats: dict = {"count": json.loads(c.get(q, where="1=1", returnCountOnly="true", f="json"))["count"]}
    if s.issue:
        spec = [{"statisticType": "max", "onStatisticField": s.issue, "outStatisticFieldName": "latest"}]
        # Some registries hold impossible future dates, so also report the latest date up to today.
        for key, where in {"latest_issue_raw": "1=1", "latest_issue": f"{s.issue} <= CURRENT_TIMESTAMP"}.items():
            try:
                got = json.loads(c.get(q, where=where, outStatistics=json.dumps(spec), f="json"))
                stats[key] = iso(next(iter(got["features"][0]["attributes"].values())))
            except (RuntimeError, KeyError, IndexError):
                stats[key] = None  # e.g. the field is text, not a date
    wheres = ["1=1"]
    if s.by:
        spec = [{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}]
        got = json.loads(c.get(q, where="1=1", groupByFieldsForStatistics=s.by, outStatistics=json.dumps(spec), f="json"))
        rows = [{k.lower(): v for k, v in f["attributes"].items()} for f in got["features"]]
        stats["by"] = {str(r[s.by.lower()]): r["n"] for r in rows}
        top = sorted(rows, key=lambda r: -r["n"])[:15]
        wheres = [f"{s.by} IS NULL" if r[s.by.lower()] is None else f"{s.by}={quote(r[s.by.lower()])}" for r in top]
    feats, raw = [], []
    for w in wheres:
        body = c.get(q, where=w, outFields="*", outSR=4326, resultRecordCount=per_group(len(wheres)), f="geojson")
        raw.append(body)
        feats += json.loads(body)["features"]
    return feats, raw, stats


def fetch_wfs(c: Client, s: Source) -> tuple[list[dict], list[bytes], dict]:
    type_name = s.url.rsplit("/", 1)[1]
    base = dict(service="WFS", version="2.0.0", request="GetFeature", typeName=type_name)
    hits = c.get(f"{s.url}/ows", **base, resultType="hits").decode()
    # GeoServer has no GROUP BY, so read just the grouping and date columns for every row.
    total = int(re.search(r'numberMatched="(\d+)"', hits)[1])
    cols = ",".join(x for x in (s.by, s.issue) if x)
    rows = []
    for start in range(0, total, 10000):
        page = c.get(f"{s.url}/ows", **base, propertyName=cols, count=10000, startIndex=start, sortBy="OBJECTID", outputFormat="application/json")
        rows += [f["properties"] for f in json.loads(page)["features"]]
    stats: dict = {"count": total, "by": {}}
    for r in rows:
        stats["by"][str(r[s.by])] = stats["by"].get(str(r[s.by]), 0) + 1
    if s.issue:
        stats["latest_issue"] = max(r[s.issue] for r in rows if r[s.issue])
    feats, raw = [], []
    for v in stats["by"]:
        flt = f"{s.by} IS NULL" if v == "None" else f"{s.by}={quote(v)}"
        body = c.get(f"{s.url}/ows", **base, CQL_FILTER=flt, count=per_group(len(stats["by"])), srsName="EPSG:4326", outputFormat="application/json")
        raw.append(body)
        feats += json.loads(body)["features"]
    return feats, raw, stats


def open_archive(path: Path) -> str:
    """Return a GDAL path. Nova Scotia ships a ZIP holding a self-extracting EXE, which is itself a ZIP."""
    with zipfile.ZipFile(path) as z:
        exe = next((n for n in z.namelist() if n.lower().endswith(".exe")), None)
        if not exe:
            return f"/vsizip/{path}"
        inner = zipfile.ZipFile(io.BytesIO(z.read(exe)))
    out = path.with_suffix("")
    for n in inner.namelist():
        if not (out / n).resolve().is_relative_to(out.resolve()):
            raise ValueError(f"unsafe path in archive: {n}")
    inner.extractall(out)  # read as an archive; the EXE is never run
    return str(next(p for p in out.rglob("*mineral_rights_dp.gdb")))


def fetch_file(c: Client, s: Source) -> tuple[list[dict], list[bytes], dict]:
    path = DOWNLOADS / s.download
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with c.http.stream("GET", s.url, timeout=600) as r:
            r.raise_for_status()
            part = path.with_suffix(".part")
            with part.open("wb") as f:
                for chunk in r.iter_bytes():
                    f.write(chunk)
        part.rename(path)
    src = open_archive(path)
    layers = [n for n, _ in pyogrio.list_layers(src)]
    layer = next((n for n in layers if s.layer and s.layer in n), layers[0])
    cols = [x for x in (s.by, s.issue) if x]
    table = pyogrio.read_dataframe(src, layer=layer, columns=cols, read_geometry=False)
    groups = table.groupby(s.by, dropna=False).head(per_group(table[s.by].nunique(dropna=False)))
    stats: dict = {"count": len(table), "layer": layer, "layers": layers}
    stats["by"] = {str(k): int(v) for k, v in table[s.by].value_counts(dropna=False).items()}
    if s.issue:
        stats["latest_issue"] = str(table[s.issue].dropna().astype(str).max())
    fids = groups.index.to_numpy()
    if src.endswith(".gdb"):
        fids = fids + 1  # File Geodatabase feature IDs start at 1
    sample = pyogrio.read_dataframe(src, layer=layer, fids=fids)
    if "EXTRCT_DT" in sample:
        stats["extracted_at"] = sorted(sample["EXTRCT_DT"].unique().tolist())
    for col in sample.select_dtypes(include=["datetime", "datetimetz"]).columns:
        sample[col] = sample[col].dt.strftime("%Y-%m-%d").where(sample[col].notna(), None)
    return json.loads(sample.to_crs(4326).to_json())["features"], [], stats


def sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(c: Client, s: Source, fake: Pseudonyms) -> str:
    fetch = {"arcgis": fetch_arcgis, "wfs": fetch_wfs, "file": fetch_file}[s.kind]
    started = datetime.now(UTC).isoformat(timespec="seconds")
    feats, raw, stats = fetch(c, s)
    out = ROOT / ("tests/fixtures" if s.cleared else "samples_restricted") / s.jur
    out.mkdir(parents=True, exist_ok=True)

    if raw:
        body = b"\n".join(raw)
        (RAW / s.jur).mkdir(parents=True, exist_ok=True)
        (RAW / s.jur / f"{s.name}.ndjson").write_bytes(body)
        source_sha = hashlib.sha256(body).hexdigest()
    else:
        source_sha = sha256_file(DOWNLOADS / s.download)

    clean, too_big = [], 0
    for f in feats:
        if len(json.dumps(f["geometry"])) > MAX_GEOMETRY_BYTES:
            too_big += 1
            continue
        props = {}
        for k, v in f["properties"].items():
            if k in s.holders:
                v = fake.holders(v, s.holders[k])
            elif BLANK.search(k):
                v = None
            props[k] = v
        clean.append({"type": "Feature", "properties": props, "geometry": f["geometry"]})
    path = out / f"{s.name}.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": clean}, ensure_ascii=False, separators=(",", ":")) + "\n")

    prov_path = out / "provenance.json"
    prov = json.loads(prov_path.read_text()) if prov_path.exists() else {}
    prov[s.name] = {
        "source_url": s.url,
        "retrieved_at": started,
        "licence": s.licence,
        "source_sha256": source_sha,
        "fixture_sha256": sha256_file(path),
        "features": len(clean),
        "left_out_large_geometry": too_big,
        "holder_fields": s.holders,
        "changes": "Reprojected to EPSG:4326. Holder names and numbers replaced; staff IDs, labels and free text blanked.",
        "source_stats": stats,
    }
    prov_path.write_text(json.dumps(prov, indent=2, ensure_ascii=False) + "\n")
    return f"ok    {s.jur}/{s.name}: {len(clean)} of {stats['count']:,}, latest issue {stats.get('latest_issue')} (raw {stats.get('latest_issue_raw')}), {too_big} too large"


def run_host(sources: list[Source]) -> list[str]:
    c, fakes, log = Client(), {}, []
    for s in sources:
        try:
            log.append(run(c, s, fakes.setdefault(s.jur, Pseudonyms())))
        except Exception as e:  # one broken source must not stop the others
            log.append(f"FAIL  {s.jur}/{s.name}: {type(e).__name__}: {str(e)[:220]}")
    return log


def main() -> int:
    wanted = set(sys.argv[1:])
    hosts: dict[str, list[Source]] = {}
    for s in SOURCES:
        if not wanted or s.jur in wanted:
            hosts.setdefault(urlsplit(s.url).netloc, []).append(s)
    with ThreadPoolExecutor(len(hosts) or 1) as pool:
        lines = [line for log in pool.map(run_host, hosts.values()) for line in log]
    print("\n".join(lines))
    return any(line.startswith("FAIL") for line in lines)


if __name__ == "__main__":
    raise SystemExit(main())
