import re

import pytest
from fastapi.testclient import TestClient

from explorer import app as web


def test_no_filters_means_no_conditions():
    base, dates, _ = web.conditions(web.Filters())
    assert (base, dates, web.missing_date(web.Filters())) == ([], [], "false")


def test_every_condition_uses_a_known_parameter_and_never_the_value():
    f = web.Filters(jurisdiction=["QC'--"], type=["claim"], mineral=["coal"], status=["active"], due_from="2027-01-01", due_to="2027-02-01", held_min=1, held_max=9, area_min=1, area_max=5, holder="x' OR 1=1")
    base, dates, params = web.conditions(f)
    text = " ".join(base + dates)
    assert len(base) == 7 and len(dates) == 4
    assert set(re.findall(r"%\((\w+)\)s", text)) == set(params)
    assert "--" not in text and "OR 1=1" not in text


def test_missing_dates_are_counted_only_for_the_date_in_use():
    assert web.missing_date(web.Filters(due_to="2027-01-01")) == "due_date IS NULL"
    assert web.missing_date(web.Filters(held_min=0)) == "issue_date IS NULL"


@pytest.mark.parametrize("body", [{"held_min": -1}, {"due_from": "soon"}, {"jurisdiction": "QC"}])
def test_bad_filters_are_rejected_before_the_database(body):
    assert TestClient(web.app).post("/api/sample", json=body).status_code == 422


def test_long_values_and_big_numbers_are_made_safe():
    assert web.cell("x" * 1000).endswith("…") and len(web.cell("x" * 1000)) == web.MAX_TEXT + 1
    assert web.cell(2**60) == str(2**60) and web.cell(True) is True and web.cell({"a": 1}) == '{"a": 1}'
