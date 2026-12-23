"""Checks on the committed source samples in tests/fixtures/<jurisdiction>/."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pyogrio
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_sample import BLANK, SOURCES, Pseudonyms  # noqa: E402

FIXTURES = ROOT / "tests/fixtures"
FILES = sorted(FIXTURES.glob("*/*.geojson"))
SPEC = {(s.jur, s.name): s for s in SOURCES}

# What a holder column may look like once names are replaced.
FAKE = r"Holder \d{4}"
FAKE_VALUE = {
    "whole": FAKE,
    "colon_pct": rf"({FAKE}: \d+\.\d+%([;,]\s+)?)+|{FAKE}",
    "paren_pct": rf"({FAKE} \(\d+(\.\d+)?%\)(, )?)+|{FAKE}",
    "dash_pct": rf"({FAKE} - \d+(\.\d+)?%([;,]\s*)?)+|{FAKE}",
    "num_name": rf"(\(9\d{{5}}\) {FAKE}(, )?)+|{FAKE}",
    "qc_list": rf"({FAKE} \(9\d{{5}}\) \d+([.,]\d+)? % \([^)]*\)[;,]?\s*)+|{FAKE}",
    "number": r"9\d{5}",
}
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.\w+|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")


def load(path):
    prov = json.loads((path.parent / "provenance.json").read_text())[path.stem]
    return json.loads(path.read_text())["features"], prov, SPEC[path.parent.name, path.stem]


def ids(path):
    return f"{path.parent.name}/{path.stem}"


def test_every_cleared_source_has_a_fixture():
    assert {ids(f) for f in FILES} == {f"{s.jur}/{s.name}" for s in SOURCES if s.cleared}


@pytest.mark.parametrize("path", FILES, ids=ids)
def test_opens_with_crs_and_matches_provenance(path):
    info = pyogrio.read_info(path)
    _, prov, _ = load(path)
    assert info["crs"] == "EPSG:4326"
    assert info["features"] == prov["features"] > 0
    assert hashlib.sha256(path.read_bytes()).hexdigest() == prov["fixture_sha256"]
    assert prov["source_url"].startswith("https://") and prov["retrieved_at"] and prov["licence"]


@pytest.mark.parametrize("path", FILES, ids=ids)
def test_expected_fields_exist(path):
    feats, _, spec = load(path)
    for column in filter(None, [spec.by, spec.issue, *spec.holders]):
        assert column in feats[0]["properties"]


@pytest.mark.parametrize("path", FILES, ids=ids)
def test_no_real_holders_or_contact_details(path):
    feats, _, spec = load(path)
    for props in (f["properties"] for f in feats):
        for column, value in props.items():
            if value is None:
                continue
            if column in spec.holders:
                assert re.fullmatch(FAKE_VALUE[spec.holders[column]], value), column
            else:
                assert not BLANK.search(column), column
            if isinstance(value, str):
                assert not CONTACT.search(value), column


@pytest.mark.parametrize(
    ("fmt", "real", "fake"),
    [
        ("num_name", "(12) Jane Doe, (345) Doe, Roe & Co.", "(900001) Holder 0001, (900002) Holder 0002"),
        ("colon_pct", "Doe Ltd.: 50.000%;  Jane Doe: 50.000%", "Holder 0001: 50.000%;  Holder 0002: 50.000%"),
        ("paren_pct", "Doe (North) Inc. (60%), Jane Doe (40%)", "Holder 0001 (60%), Holder 0002 (40%)"),
        ("dash_pct", "Doe-Roe Inc. - 100%", "Holder 0001 - 100%"),
        ("qc_list", "Doe inc. (77) 100 % (responsable)", "Holder 0001 (900001) 100 % (responsable)"),
        ("paren_pct", "Jane Doe, share unknown", "Holder 0001"),  # unknown shape hides everything
        ("whole", "Doe, Jane", "Holder 0001"),
    ],
)
def test_pseudonyms(fmt, real, fake):
    assert Pseudonyms().holders(real, fmt) == fake


def test_restricted_samples_are_not_tracked():
    tracked = subprocess.run(["git", "ls-files", "samples_restricted", "data"], cwd=ROOT, capture_output=True, text=True, check=True)
    assert tracked.stdout == ""
