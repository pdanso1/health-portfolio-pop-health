import pandas as pd
import pytest
from data.loader import filter_data, _age_group


def test_age_group_under_35():
    assert _age_group(17) == "18-34"
    assert _age_group(34.9) == "18-34"


def test_age_group_boundaries():
    assert _age_group(35) == "35-49"
    assert _age_group(49.9) == "35-49"
    assert _age_group(50) == "50-64"
    assert _age_group(64.9) == "50-64"
    assert _age_group(65) == "65+"
    assert _age_group(90) == "65+"


def _make_data(patient_rows, condition_rows=None):
    pts = pd.DataFrame(patient_rows)
    return {
        "patients": pts,
        "conditions": pd.DataFrame(condition_rows or [], columns=["PATIENT", "CODE"]),
        "observations": pd.DataFrame(columns=["PATIENT"]),
        "encounters": pd.DataFrame(columns=["PATIENT"]),
        "procedures": pd.DataFrame(columns=["PATIENT"]),
    }


def test_filter_by_gender_keeps_matching():
    data = _make_data([
        {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
        {"Id": "p2", "GENDER": "F", "AGE_GROUP": "35-49", "ZIP3": "551"},
    ])
    result = filter_data(data, "All", "M", "All")
    assert list(result["patients"]["Id"]) == ["p1"]


def test_filter_by_gender_removes_non_matching():
    data = _make_data([
        {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
        {"Id": "p2", "GENDER": "F", "AGE_GROUP": "35-49", "ZIP3": "551"},
    ])
    result = filter_data(data, "All", "M", "All")
    assert "p2" not in list(result["patients"]["Id"])


def test_filter_propagates_to_conditions():
    data = {
        "patients": pd.DataFrame([
            {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
            {"Id": "p2", "GENDER": "F", "AGE_GROUP": "35-49", "ZIP3": "551"},
        ]),
        "conditions": pd.DataFrame([
            {"PATIENT": "p1", "CODE": 123},
            {"PATIENT": "p2", "CODE": 456},
        ]),
        "observations": pd.DataFrame(columns=["PATIENT"]),
        "encounters": pd.DataFrame(columns=["PATIENT"]),
        "procedures": pd.DataFrame(columns=["PATIENT"]),
    }
    result = filter_data(data, "All", "F", "All")
    assert list(result["conditions"]["PATIENT"]) == ["p2"]


def test_filter_all_returns_unchanged():
    data = _make_data([
        {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
        {"Id": "p2", "GENDER": "F", "AGE_GROUP": "35-49", "ZIP3": "551"},
    ])
    result = filter_data(data, "All", "All", "All")
    assert len(result["patients"]) == 2


def test_filter_by_age_group():
    data = _make_data([
        {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
        {"Id": "p2", "GENDER": "M", "AGE_GROUP": "35-49", "ZIP3": "551"},
    ])
    result = filter_data(data, "65+", "All", "All")
    assert list(result["patients"]["Id"]) == ["p1"]


def test_filter_by_zip3():
    data = _make_data([
        {"Id": "p1", "GENDER": "M", "AGE_GROUP": "65+", "ZIP3": "551"},
        {"Id": "p2", "GENDER": "M", "AGE_GROUP": "35-49", "ZIP3": "021"},
    ])
    result = filter_data(data, "All", "All", "551")
    assert list(result["patients"]["Id"]) == ["p1"]
