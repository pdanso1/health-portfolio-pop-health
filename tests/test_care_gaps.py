import pandas as pd
import pytest
from modules.care_gaps import compute_care_gaps


@pytest.fixture
def three_adults():
    return pd.DataFrame({
        "Id": ["p1", "p2", "p3"],
        "AGE": [60.0, 45.0, 30.0],
        "GENDER": ["M", "F", "M"],
    })


@pytest.fixture
def two_diabetics():
    # p1 and p2 have active diabetes, p3 does not
    return pd.DataFrame({
        "PATIENT": ["p1", "p2"],
        "CODE": [44054006, 44054006],
        "STOP": [pd.NaT, pd.NaT],
    })


@pytest.fixture
def encounters_all_wellness_recent():
    # All three had a wellness encounter very recently — enc max date is our ref date
    return pd.DataFrame({
        "PATIENT": ["p1", "p2", "p3"],
        "START": [pd.Timestamp("2026-05-01")] * 3,
        "ENCOUNTERCLASS": ["wellness", "wellness", "wellness"],
        "DESCRIPTION": ["", "", ""],
    })


@pytest.fixture
def hba1c_for_p1_only():
    # p1 has recent HbA1c (within 12 months of ref), p2 does not
    return pd.DataFrame({
        "PATIENT": ["p1"],
        "CODE": ["4548-4"],
        "DATE": [pd.Timestamp("2025-10-01")],
    })


@pytest.fixture
def empty_procedures():
    return pd.DataFrame(columns=["PATIENT", "CODE", "START"])


def test_p2_has_hba1c_gap(three_adults, two_diabetics, encounters_all_wellness_recent, hba1c_for_p1_only, empty_procedures):
    gaps = compute_care_gaps(three_adults, two_diabetics, hba1c_for_p1_only, encounters_all_wellness_recent, empty_procedures)
    gap_ids = list(gaps["hba1c"]["drill_down"]["Patient ID"])
    assert "p2" in gap_ids


def test_p1_no_hba1c_gap(three_adults, two_diabetics, encounters_all_wellness_recent, hba1c_for_p1_only, empty_procedures):
    gaps = compute_care_gaps(three_adults, two_diabetics, hba1c_for_p1_only, encounters_all_wellness_recent, empty_procedures)
    gap_ids = list(gaps["hba1c"]["drill_down"]["Patient ID"])
    assert "p1" not in gap_ids


def test_wellness_all_recent_no_gap(three_adults, two_diabetics, encounters_all_wellness_recent, hba1c_for_p1_only, empty_procedures):
    gaps = compute_care_gaps(three_adults, two_diabetics, hba1c_for_p1_only, encounters_all_wellness_recent, empty_procedures)
    assert gaps["wellness"]["gap_count"] == 0


def test_wellness_gap_when_no_encounters(three_adults, two_diabetics, empty_procedures):
    no_enc = pd.DataFrame(columns=["PATIENT", "START", "ENCOUNTERCLASS", "DESCRIPTION"])
    no_obs = pd.DataFrame(columns=["PATIENT", "CODE", "DATE"])
    gaps = compute_care_gaps(three_adults, two_diabetics, no_obs, no_enc, empty_procedures)
    assert gaps["wellness"]["gap_count"] == 3


def test_rag_red_above_30_pct():
    # 4 diabetics, 3 with no HbA1c = 75% -> red
    pts = pd.DataFrame({"Id": ["a", "b", "c", "d"], "AGE": [60.0] * 4, "GENDER": ["M"] * 4})
    conds = pd.DataFrame({"PATIENT": ["a", "b", "c", "d"], "CODE": [44054006] * 4, "STOP": [pd.NaT] * 4})
    obs = pd.DataFrame({"PATIENT": ["a"], "CODE": ["4548-4"], "DATE": [pd.Timestamp("2026-03-01")]})
    enc = pd.DataFrame({"PATIENT": ["a"], "START": [pd.Timestamp("2026-05-01")], "ENCOUNTERCLASS": ["wellness"], "DESCRIPTION": [""]})
    procs = pd.DataFrame(columns=["PATIENT", "CODE", "START"])
    gaps = compute_care_gaps(pts, conds, obs, enc, procs)
    assert gaps["hba1c"]["rag"] == "red"


def test_rag_green_below_15_pct():
    # 10 diabetics, 1 with no HbA1c = 10% -> green
    n = 10
    pts = pd.DataFrame({"Id": [f"p{i}" for i in range(n)], "AGE": [60.0] * n, "GENDER": ["M"] * n})
    conds = pd.DataFrame({"PATIENT": [f"p{i}" for i in range(n)], "CODE": [44054006] * n, "STOP": [pd.NaT] * n})
    # 9 patients have recent HbA1c, p9 does not
    obs = pd.DataFrame({
        "PATIENT": [f"p{i}" for i in range(9)],
        "CODE": ["4548-4"] * 9,
        "DATE": [pd.Timestamp("2026-03-01")] * 9,
    })
    enc = pd.DataFrame({"PATIENT": ["p0"], "START": [pd.Timestamp("2026-05-01")], "ENCOUNTERCLASS": ["wellness"], "DESCRIPTION": [""]})
    procs = pd.DataFrame(columns=["PATIENT", "CODE", "START"])
    gaps = compute_care_gaps(pts, conds, obs, enc, procs)
    assert gaps["hba1c"]["rag"] == "green"


def test_gap_result_keys(three_adults, two_diabetics, encounters_all_wellness_recent, hba1c_for_p1_only, empty_procedures):
    gaps = compute_care_gaps(three_adults, two_diabetics, hba1c_for_p1_only, encounters_all_wellness_recent, empty_procedures)
    assert set(gaps.keys()) == {"hba1c", "bp", "wellness", "foot_exam"}
    for g in gaps.values():
        assert "name" in g
        assert "gap_rate" in g
        assert "gap_count" in g
        assert "eligible_count" in g
        assert "rag" in g
        assert "drill_down" in g


def test_rag_amber_15_to_29_pct():
    # 4 diabetics, 1 without HbA1c = 25% -> amber
    pts = pd.DataFrame({"Id": ["a", "b", "c", "d"], "AGE": [60.0] * 4, "GENDER": ["M"] * 4})
    conds = pd.DataFrame({"PATIENT": ["a", "b", "c", "d"], "CODE": [44054006] * 4, "STOP": [pd.NaT] * 4})
    obs = pd.DataFrame({
        "PATIENT": ["a", "b", "c"],
        "CODE": ["4548-4", "4548-4", "4548-4"],
        "DATE": [pd.Timestamp("2026-03-01")] * 3,
    })
    enc = pd.DataFrame({"PATIENT": ["a"], "START": [pd.Timestamp("2026-05-01")], "ENCOUNTERCLASS": ["wellness"], "DESCRIPTION": [""]})
    procs = pd.DataFrame(columns=["PATIENT", "CODE", "START"])
    gaps = compute_care_gaps(pts, conds, obs, enc, procs)
    assert gaps["hba1c"]["rag"] == "amber"


def test_rag_na_when_no_eligible():
    # No diabetics in cohort -> hba1c and foot_exam have no eligible patients
    pts = pd.DataFrame({"Id": ["p1"], "AGE": [60.0], "GENDER": ["M"]})
    conds = pd.DataFrame(columns=["PATIENT", "CODE", "STOP"])
    obs = pd.DataFrame(columns=["PATIENT", "CODE", "DATE"])
    enc = pd.DataFrame({"PATIENT": ["p1"], "START": [pd.Timestamp("2026-05-01")], "ENCOUNTERCLASS": ["wellness"], "DESCRIPTION": [""]})
    procs = pd.DataFrame(columns=["PATIENT", "CODE", "START"])
    gaps = compute_care_gaps(pts, conds, obs, enc, procs)
    assert gaps["hba1c"]["rag"] == "n/a"
    assert gaps["hba1c"]["eligible_count"] == 0
