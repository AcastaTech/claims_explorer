"""Compare 20 random current tenures per jurisdiction with the live registry.

Needs DB_HOST, DB_PORT and DB_PASSWORD. Prints counts only, never holder names.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from loader.load import Http, column_name  # noqa: E402
from loader.sources import DATASETS  # noqa: E402

ID = {"on_claims": "TENURE_NUMBER_ID", "sk_dispositions": "DISPOSIT_1", "yt_quartz_claims": "GRANT_NUMBER", "nu_claims": "CLAIM_NUM", "mb_claims": "CNUMBER",
      "nl_staked_claims": "LICENSE_NBR", "nb_claims": "TENURE_NUMBER_ID", "bc_tenures": "TENURE_NUMBER_ID"}
SKIP = {"objectid", "shape_area", "shape_len", "feature_area_sqm", "feature_length_m"}


def check(item):
    name, rows = item
    d, http = next(d for d in DATASETS if d.name == name), Http()
    good, bad = 0, []
    for official_id, attributes in rows:
        if d.kind == "wfs":
            body = http.get(f"{d.url}/ows", service="WFS", version="2.0.0", request="GetFeature", typeName=d.url.rsplit("/", 1)[1], CQL_FILTER=f"{ID[name]}={official_id}", outputFormat="application/json")
        else:
            body = http.get(f"{d.url}/query", where=f"{ID[name]}='{official_id}'", outFields="*", returnGeometry="false", f="geojson")
        feats = json.loads(body)["features"]
        if not feats:
            bad.append((official_id, "not listed now"))
            continue
        live = {column_name(k): v for k, v in feats[0]["properties"].items()}
        # Dates are stored in another form, so compare text and numbers here.
        diff = [k for k, v in attributes.items() if k in live and k not in SKIP and "T" not in str(v)[10:11] and str(v).rstrip("Z") != str(live[k]).rstrip("Z") and not (isinstance(v, int | float) and abs(v - (live[k] or 0)) < 1e-6)]
        good, bad = (good + 1, bad) if not diff else (good, [*bad, (official_id, diff)])
    return f"{name}: {good} of {len(rows)} match {bad or ''}"


with psycopg.connect(host=os.environ["DB_HOST"], port=os.environ["DB_PORT"], dbname="claims", user="loader", password=os.environ["DB_PASSWORD"], options="-c default_transaction_read_only=on") as conn:
    samples = {n: conn.execute("SELECT official_id, attributes FROM core.current_tenures WHERE dataset = %s ORDER BY md5(official_id || current_date::text) LIMIT 20", [n]).fetchall() for n in ID}
with ThreadPoolExecutor(len(samples)) as pool:
    print("\n".join(pool.map(check, samples.items())))
