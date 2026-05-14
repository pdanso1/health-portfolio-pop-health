from __future__ import annotations
import pandas as pd
from datetime import timedelta

LOOKBACK = timedelta(days=365)
LOINC_HBA1C = "4548-4"
LOINC_BP_SYSTOLIC = "8480-6"
SNOMED_DIABETES = 44054006
SNOMED_HYPERTENSION = 59621000
SNOMED_FOOT_EXAM = 410942007


def _ref_date(encounters: pd.DataFrame) -> pd.Timestamp:
    if encounters.empty or "START" not in encounters.columns:
        return pd.Timestamp.now()
    m = encounters["START"].max()
    return m if pd.notna(m) else pd.Timestamp.now()


def _active_patient_ids(conditions: pd.DataFrame, snomed_code: int) -> set[str]:
    if conditions.empty or "STOP" not in conditions.columns:
        return set()
    return set(
        conditions[(conditions["CODE"] == snomed_code) & conditions["STOP"].isna()]["PATIENT"]
    )


def _last_obs_by_loinc(observations: pd.DataFrame, loinc: str, ids: set[str]) -> pd.Series:
    subset = observations[
        observations["PATIENT"].isin(ids) &
        (observations["CODE"].astype(str) == loinc)
    ]
    return subset.groupby("PATIENT")["DATE"].max()


def _last_wellness_encounter(encounters: pd.DataFrame, ids: set[str]) -> pd.Series:
    if encounters.empty:
        return pd.Series(dtype="datetime64[ns]")
    subset = encounters[
        encounters["PATIENT"].isin(ids) &
        (
            encounters["ENCOUNTERCLASS"].str.lower().isin(["wellness", "annual"]) |
            encounters["DESCRIPTION"].str.lower().str.contains("annual|wellness", na=False)
        )
    ]
    return subset.groupby("PATIENT")["START"].max()


def _last_procedure_by_code(procedures: pd.DataFrame, snomed: int, ids: set[str]) -> pd.Series:
    if procedures.empty:
        return pd.Series(dtype="datetime64[ns]")
    subset = procedures[procedures["PATIENT"].isin(ids) & (procedures["CODE"] == snomed)]
    return subset.groupby("PATIENT")["START"].max()


def _build_gap(
    patients: pd.DataFrame,
    eligible_ids: set[str],
    last_care: pd.Series,
    ref_date: pd.Timestamp,
    name: str,
) -> dict:
    eligible = patients[patients["Id"].isin(eligible_ids)][["Id", "AGE", "GENDER"]].copy()
    eligible["_last"] = pd.to_datetime(eligible["Id"].map(last_care.to_dict()))
    eligible["gap"] = eligible["_last"].isna() | (eligible["_last"] < ref_date - LOOKBACK)
    eligible["Last Care"] = eligible["_last"].apply(
        lambda d: d.date().isoformat() if pd.notna(d) else "Never"
    )
    with_gap = eligible[eligible["gap"]]
    gap_count = len(with_gap)
    eligible_count = len(eligible)
    gap_rate = round(gap_count / eligible_count * 100, 1) if eligible_count > 0 else 0.0

    if eligible_count == 0:
        rag = "n/a"
    elif gap_rate < 15:
        rag = "green"
    elif gap_rate < 30:
        rag = "amber"
    else:
        rag = "red"

    drill = with_gap[["Id", "AGE", "GENDER", "Last Care"]].rename(
        columns={"Id": "Patient ID", "AGE": "Age", "GENDER": "Gender"}
    ).copy()
    drill["Age"] = drill["Age"].apply(lambda a: int(a) if pd.notna(a) else None)

    return {
        "name": name,
        "gap_rate": gap_rate,
        "gap_count": gap_count,
        "eligible_count": eligible_count,
        "rag": rag,
        "drill_down": drill.reset_index(drop=True),
    }


def compute_care_gaps(
    patients: pd.DataFrame,
    conditions: pd.DataFrame,
    observations: pd.DataFrame,
    encounters: pd.DataFrame,
    procedures: pd.DataFrame,
) -> dict[str, dict]:
    ref = _ref_date(encounters)
    adult_ids = set(patients[patients["AGE"] >= 18]["Id"])
    diabetic_ids = _active_patient_ids(conditions, SNOMED_DIABETES) & adult_ids
    hypertensive_ids = _active_patient_ids(conditions, SNOMED_HYPERTENSION) & adult_ids

    return {
        "hba1c": _build_gap(
            patients, diabetic_ids,
            _last_obs_by_loinc(observations, LOINC_HBA1C, diabetic_ids),
            ref, "Diabetic HbA1c Overdue",
        ),
        "bp": _build_gap(
            patients, hypertensive_ids,
            _last_obs_by_loinc(observations, LOINC_BP_SYSTOLIC, hypertensive_ids),
            ref, "Hypertension BP Check Overdue",
        ),
        "wellness": _build_gap(
            patients, adult_ids,
            _last_wellness_encounter(encounters, adult_ids),
            ref, "Annual Wellness Visit Overdue",
        ),
        "foot_exam": _build_gap(
            patients, diabetic_ids,
            _last_procedure_by_code(procedures, SNOMED_FOOT_EXAM, diabetic_ids),
            ref, "Diabetic Foot Exam Overdue",
        ),
    }
