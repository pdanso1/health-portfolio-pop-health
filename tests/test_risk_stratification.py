import pandas as pd
import pytest
from modules.risk_stratification import compute_risk_scores

_EMPTY_ENC = pd.DataFrame({"PATIENT": pd.Series(dtype=str), "START": pd.Series(dtype="datetime64[ns]")})
_EMPTY_OBS = pd.DataFrame({"PATIENT": pd.Series(dtype=str), "CODE": pd.Series(dtype=str), "DATE": pd.Series(dtype="datetime64[ns]"), "VALUE": pd.Series(dtype=str)})


def _pts(*rows):
    return pd.DataFrame(rows)


def _active_cond(patient, code):
    return {"PATIENT": patient, "CODE": code, "STOP": pd.NaT}


def _resolved_cond(patient, code):
    return {"PATIENT": patient, "CODE": code, "STOP": pd.Timestamp("2020-01-01")}


def test_high_risk_65plus_diabetes_ckd():
    # age 70 (+2) + diabetes (+2) + CKD (+2) = 6 -> High
    pts = _pts({"Id": "p1", "AGE": 70.0, "GENDER": "M"})
    conds = pd.DataFrame([_active_cond("p1", 44054006), _active_cond("p1", 431855005)])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p1"].iloc[0]
    assert row["Tier"] == "High"
    assert row["Score"] >= 6


def test_low_risk_young_no_conditions():
    pts = _pts({"Id": "p2", "AGE": 28.0, "GENDER": "F"})
    conds = pd.DataFrame(columns=["PATIENT", "CODE", "STOP"])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p2"].iloc[0]
    assert row["Tier"] == "Low"
    assert row["Score"] <= 2


def test_medium_risk_50s_diabetes_hypertension():
    # age 55 (+1) + diabetes (+2) + hypertension (+1) = 4 -> Medium
    pts = _pts({"Id": "p3", "AGE": 55.0, "GENDER": "M"})
    conds = pd.DataFrame([_active_cond("p3", 44054006), _active_cond("p3", 59621000)])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p3"].iloc[0]
    assert row["Tier"] == "Medium"
    assert 3 <= row["Score"] <= 5


def test_resolved_condition_not_scored():
    # age 70 (+2), resolved diabetes — only age contributes
    pts = _pts({"Id": "p4", "AGE": 70.0, "GENDER": "F"})
    conds = pd.DataFrame([_resolved_cond("p4", 44054006)])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p4"].iloc[0]
    assert row["Score"] == 2


def test_sorted_by_score_descending():
    pts = _pts(
        {"Id": "high", "AGE": 70.0, "GENDER": "M"},
        {"Id": "low", "AGE": 25.0, "GENDER": "F"},
    )
    conds = pd.DataFrame([_active_cond("high", 44054006), _active_cond("high", 431855005)])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    scores = df["Score"].tolist()
    assert scores == sorted(scores, reverse=True)


def test_contributing_factors_mention_diabetes():
    pts = _pts({"Id": "p5", "AGE": 70.0, "GENDER": "M"})
    conds = pd.DataFrame([_active_cond("p5", 44054006)])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p5"].iloc[0]
    assert "Diabetes" in row["Contributing Factors"]


def test_five_plus_encounters_adds_point():
    pts = _pts({"Id": "p6", "AGE": 30.0, "GENDER": "M"})
    conds = pd.DataFrame(columns=["PATIENT", "CODE", "STOP"])
    enc = pd.DataFrame({
        "PATIENT": ["p6"] * 6,
        "START": [pd.Timestamp("2026-01-01")] * 6,
    })
    df = compute_risk_scores(pts, conds, enc, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p6"].iloc[0]
    assert row["Score"] >= 1


def test_three_plus_chronic_conditions_bonus():
    # age 30 (0pts) + diabetes(+2) + hypertension(+1) + COPD(+2) = 5, plus +2 for 3+ chronic = 7 -> High
    pts = _pts({"Id": "p7", "AGE": 30.0, "GENDER": "M"})
    conds = pd.DataFrame([
        _active_cond("p7", 44054006),
        _active_cond("p7", 59621000),
        _active_cond("p7", 13645005),
    ])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p7"].iloc[0]
    assert row["Score"] >= 7


def test_ckd_stage_codes_trigger_ckd_score():
    # CKD is matched via list of stage codes — stage 3 code should score
    pts = _pts({"Id": "p8", "AGE": 30.0, "GENDER": "M"})
    conds = pd.DataFrame([_active_cond("p8", 433144002)])  # CKD stage 3
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "p8"].iloc[0]
    assert row["Score"] >= 2  # CKD = +2


def test_bmi_over_35_adds_point():
    pts = _pts({"Id": "p9", "AGE": 30.0, "GENDER": "F"})
    conds = pd.DataFrame(columns=["PATIENT", "CODE", "STOP"])
    enc = pd.DataFrame({"PATIENT": ["p9"], "START": [pd.Timestamp("2026-01-01")]})
    obs = pd.DataFrame({
        "PATIENT": ["p9"],
        "CODE": ["39156-5"],
        "DATE": [pd.Timestamp("2025-06-01")],
        "VALUE": ["38.5"],
    })
    df = compute_risk_scores(pts, conds, enc, obs)
    row = df[df["Patient ID"] == "p9"].iloc[0]
    assert row["Score"] >= 1
    assert "BMI" in row["Contributing Factors"]


def test_contributing_factors_capitalised():
    pts = _pts({"Id": "px", "AGE": 55.0, "GENDER": "M"})
    conds = pd.DataFrame([_active_cond("px", 44054006)])  # diabetes
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "px"].iloc[0]
    # Should say "Diabetes" not "diabetes"
    assert "Diabetes" in row["Contributing Factors"]


def test_three_plus_bonus_with_copd_hf_plus_diabetes():
    # COPD + HF + Diabetes = 3 unique chronic conditions
    # COPD/HF gate (+2) + diabetes (+2) + 3+ bonus (+2) = 6 -> High
    pts = _pts({"Id": "pm", "AGE": 30.0, "GENDER": "M"})
    conds = pd.DataFrame([
        _active_cond("pm", 13645005),   # COPD
        _active_cond("pm", 84114007),   # Heart Failure
        _active_cond("pm", 44054006),   # Diabetes
    ])
    df = compute_risk_scores(pts, conds, _EMPTY_ENC, _EMPTY_OBS)
    row = df[df["Patient ID"] == "pm"].iloc[0]
    # age 30 = 0, COPD/HF=+2, diabetes=+2, 3 chronic conditions=+2 = 6 -> High
    assert row["Score"] == 6
    assert row["Tier"] == "High"
