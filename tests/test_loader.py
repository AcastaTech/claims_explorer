"""Checks on the loader that need no database."""

import json
from pathlib import Path

import pytest

from loader.holders import looks_like_company, split_holders
from loader.mapping import GROUND, SOURCE_ONLY, STATUS, TENURES
from loader.publish import guard
from loader.sources import DATASETS, JURISDICTIONS

ROOT = Path(__file__).resolve().parent.parent


def test_every_dataset_is_mapped_once():
    assert sorted(d.name for d in DATASETS) == sorted([*TENURES, *GROUND, *SOURCE_ONLY])


def test_all_thirteen_jurisdictions_are_listed():
    assert len(JURISDICTIONS) == 13
    assert {d.jur for d in DATASETS} == set(JURISDICTIONS) - {"AB", "PE"}


def test_unlicensed_sources_are_not_cleared_to_publish():
    assert not any(JURISDICTIONS[j][1] for j in ("ON", "NL", "NB", "MB", "NT"))


@pytest.mark.parametrize(
    ("text", "fmt", "expected"),
    [
        ("(50) A, B Ltd., (50) Doe, Jane", "pct_name", [("A, B Ltd.", "", 50), ("Doe, Jane", "", 50)]),
        ("Doe inc. (77) 100 % (responsable)", "qc_list", [("Doe inc.", "77", 100)]),
        ("A Inc.: 20.000%;  B: 80.000%", "colon_pct", [("A Inc.", "", 20), ("B", "", 80)]),
        ("A (North) Inc. (60%), B (40%)", "paren_pct", [("A (North) Inc.", "", 60), ("B", "", 40)]),
        ("Doe-Roe Inc. - 100%", "dash_pct", [("Doe-Roe Inc.", "", 100)]),
        ("A inc. (1) 30 % (rep); B x. (y) (2) 30 %; C (3) 40 %", "qc_list", [("A inc.", "1", 30), ("B x. (y)", "2", 30), ("C", "3", 40)]),
        ("A Inc.: 49.000%  B: 51.000%", "colon_pct", [("A Inc.", "", 49), ("B", "", 51)]),
        ("no percent here", "paren_pct", [("no percent here", "", None)]),
        (None, "whole", []),
    ],
)
def test_split_holders(text, fmt, expected):
    assert split_holders(text, fmt) == expected


def test_people_are_not_taken_for_companies():
    assert looks_like_company("9999-1234 Québec inc.") and looks_like_company("Northern Gold Corp")
    assert not looks_like_company("Doe, Jane")


def test_partial_download_is_refused():
    guard(before=10_000, kept=9_500)
    guard(before=0, kept=0)
    with pytest.raises(RuntimeError):
        guard(before=10_000, kept=6_000)


@pytest.mark.parametrize("path", sorted((ROOT / "tests/fixtures").glob("*/provenance.json")), ids=lambda p: p.parent.name)
def test_statuses_seen_in_the_audit_are_mapped(path):
    columns = {"TENURE_STATUS", "CLAIM_STAT", "LEASE_STAT", "PERMIT_STA", "STATUS_DS", "STI_DES_AN", "DISPOSIT_3"}
    for f in path.parent.glob("*.geojson"):
        for feat in json.loads(f.read_text())["features"]:
            for c in columns & feat["properties"].keys():
                v = feat["properties"][c]
                assert v is None or v.upper() in STATUS, v


def test_download_resumes_after_a_dropped_connection(tmp_path, monkeypatch):
    import httpx

    from loader import load

    body, seen = bytes(range(256)) * 20, []

    class Dropped(httpx.SyncByteStream):
        def __iter__(self):
            yield body[:2000]
            raise httpx.RemoteProtocolError("peer closed connection")

    def server(request):
        seen.append(request.headers.get("range"))
        if len(seen) == 1:
            return httpx.Response(200, headers={"last-modified": "x"}, stream=Dropped())
        start = int(seen[-1].removeprefix("bytes=").rstrip("-"))
        return httpx.Response(206, headers={"last-modified": "x"}, content=body[start:])

    monkeypatch.setattr(load.time, "sleep", lambda s: None)
    http = load.Http()
    http.c = httpx.Client(transport=httpx.MockTransport(server))
    http.download("https://example.test/f.zip", tmp_path / "f.zip")
    assert (tmp_path / "f.zip").read_bytes() == body
    assert seen[0] is None and seen[1].startswith("bytes=")


def test_smaller_pages_when_the_server_struggles():
    from loader import load
    from loader.sources import Dataset

    asked = []

    class Server:
        def get(self, url, attempts=6, **p):
            if p.get("returnCountOnly"):
                return b'{"count": 10}'
            if "resultRecordCount" not in p:
                return b'{"maxRecordCount": 1000, "fields": [{"name": "OBJECTID", "type": "esriFieldTypeOID"}]}'
            asked.append(p["resultRecordCount"])
            if p["resultRecordCount"] > 5:
                raise RuntimeError("timeout")
            ids = range(int(p["where"].split(">")[1]) + 1, 10)
            return json.dumps({"features": [{"properties": {"OBJECTID": i}, "geometry": None} for i in ids][: p["resultRecordCount"]]}).encode()

    loader = load.Loader.__new__(load.Loader)
    loader.http, loader.keep = Server(), lambda *a, **k: None
    _, expected, batches = loader.arcgis(Dataset("x", "ON", "https://example.test/0"))
    assert [row[0] for batch in batches for row in batch] == list(range(expected))
    assert min(asked) <= 5


def test_quebec_available_land_checks_restrictions_before_saying_open():
    from loader.mapping import GROUND
    from loader.publish import OVERLAYS

    assert "restricted_pieces" in OVERLAYS["qc_available_land"]
    status = GROUND["qc_available_land"].status
    assert status.index("'restricted'") < status.index("'unknown'") < status.index("'open'")
