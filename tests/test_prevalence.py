import pandas as pd
import pytest
from modules.prevalence import compute_prevalence, SNOMED_CONDITIONS, CDC_BENCHMARKS


@pytest.fixture
def three_patients():
    return pd.DataFrame({"Id": ["p1", "p2", "p3"]})


@pytest.fixture
def two_diabetic_one_hypertensive():
    return pd.DataFrame({
        "PATIENT": ["p1", "p2", "p3"],
        "CODE": [44054006, 44054006, 59621000],
        "STOP": [pd.NaT, pd.NaT, pd.NaT],
    })


def test_prevalence_count_correct(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    row = df[df["Condition"] == "Type 2 Diabetes"].iloc[0]
    assert row["Count"] == 2


def test_prevalence_pct_correct(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    row = df[df["Condition"] == "Type 2 Diabetes"].iloc[0]
    assert abs(row["Prevalence (%)"] - 66.7) < 0.2


def test_resolved_condition_excluded(three_patients):
    conds = pd.DataFrame({
        "PATIENT": ["p1"],
        "CODE": [44054006],
        "STOP": [pd.Timestamp("2020-01-01")],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Type 2 Diabetes"].iloc[0]
    assert row["Count"] == 0


def test_sorted_descending(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    pcts = df["Prevalence (%)"].tolist()
    assert pcts == sorted(pcts, reverse=True)


def test_all_conditions_present(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    assert set(df["Condition"]) == set(SNOMED_CONDITIONS.keys())


def test_cdc_benchmark_diabetes(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    row = df[df["Condition"] == "Type 2 Diabetes"].iloc[0]
    assert row["CDC Benchmark (%)"] == CDC_BENCHMARKS["Type 2 Diabetes"]


def test_no_benchmark_for_atrial_fib(three_patients, two_diabetic_one_hypertensive):
    df = compute_prevalence(three_patients, two_diabetic_one_hypertensive)
    row = df[df["Condition"] == "Atrial Fibrillation"].iloc[0]
    assert row["CDC Benchmark (%)"] == CDC_BENCHMARKS["Atrial Fibrillation"]


def test_ckd_matches_stage_codes(three_patients):
    conds = pd.DataFrame({
        "PATIENT": ["p1", "p2"],
        "CODE": [431855005, 433144002],  # CKD stage 1 and stage 3
        "STOP": [pd.NaT, pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Chronic Kidney Disease"].iloc[0]
    assert row["Count"] == 2


def test_depression_matches_either_code(three_patients):
    # SYNTHEA uses 370143000 and 36923009 — both must count
    conds = pd.DataFrame({
        "PATIENT": ["p1", "p2"],
        "CODE": [370143000, 36923009],
        "STOP": [pd.NaT, pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Depression"].iloc[0]
    assert row["Count"] == 2


def test_obesity_matches_either_code(three_patients):
    # SYNTHEA uses 162864005 (primary) and 408512008 — both must count
    conds = pd.DataFrame({
        "PATIENT": ["p1", "p2"],
        "CODE": [162864005, 408512008],
        "STOP": [pd.NaT, pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Obesity"].iloc[0]
    assert row["Count"] == 2


def test_copd_new_code(three_patients):
    conds = pd.DataFrame({
        "PATIENT": ["p1"],
        "CODE": [185086009],
        "STOP": [pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "COPD"].iloc[0]
    assert row["Count"] == 1


def test_chd_new_code(three_patients):
    conds = pd.DataFrame({
        "PATIENT": ["p1"],
        "CODE": [414545008],
        "STOP": [pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Coronary Heart Disease"].iloc[0]
    assert row["Count"] == 1


def test_heart_failure_new_code(three_patients):
    conds = pd.DataFrame({
        "PATIENT": ["p1"],
        "CODE": [88805009],
        "STOP": [pd.NaT],
    })
    df = compute_prevalence(three_patients, conds)
    row = df[df["Condition"] == "Heart Failure"].iloc[0]
    assert row["Count"] == 1


def test_zero_patients_returns_zero_pct():
    patients = pd.DataFrame({"Id": pd.Series(dtype=str)})
    conds = pd.DataFrame({"PATIENT": pd.Series(dtype=str), "CODE": pd.Series(dtype=int), "STOP": pd.Series(dtype="datetime64[ns]")})
    df = compute_prevalence(patients, conds)
    assert (df["Prevalence (%)"] == 0).all()
