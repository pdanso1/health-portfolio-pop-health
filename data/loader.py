from __future__ import annotations
import pandas as pd
import streamlit as st
from pathlib import Path
from datetime import date

MN_PATH = Path.home() / "synthea_data" / "csv" / "csv"
MA_PATH = Path.home() / "synthea_data" / "csv_national" / "csv"
SAMPLE_PATH = Path(__file__).parent / "sample"

_TODAY = pd.Timestamp(date.today())


def _age_group(age: float) -> str:
    if age < 35:
        return "18-34"
    if age < 50:
        return "35-49"
    if age < 65:
        return "50-64"
    return "65+"


@st.cache_data
def load_cohort(cohort: str) -> dict[str, pd.DataFrame]:
    """Load and cache SYNTHEA CSVs. cohort: 'mn' or 'ma'. Falls back to sample/ if local data missing."""
    path = MN_PATH if cohort == "mn" else MA_PATH
    if not (path / "patients.csv").exists():
        path = SAMPLE_PATH

    patients = pd.read_csv(path / "patients.csv", parse_dates=["BIRTHDATE", "DEATHDATE"])
    conditions = pd.read_csv(path / "conditions.csv", parse_dates=["START", "STOP"])

    observations = pd.read_csv(path / "observations.csv")
    observations["DATE"] = pd.to_datetime(observations["DATE"], utc=True).dt.tz_localize(None)

    encounters = pd.read_csv(path / "encounters.csv")
    encounters["START"] = pd.to_datetime(encounters["START"], utc=True).dt.tz_localize(None)
    encounters["STOP"] = pd.to_datetime(encounters["STOP"], utc=True, errors="coerce").dt.tz_localize(None)

    procedures = pd.read_csv(path / "procedures.csv")
    procedures["START"] = pd.to_datetime(procedures["START"], utc=True).dt.tz_localize(None)
    procedures["STOP"] = pd.to_datetime(procedures["STOP"], utc=True, errors="coerce").dt.tz_localize(None)

    patients["AGE"] = patients["BIRTHDATE"].apply(
        lambda b: (_TODAY - b).days / 365.25 if pd.notna(b) else None
    )
    patients["AGE_GROUP"] = patients["AGE"].apply(
        lambda a: _age_group(a) if pd.notna(a) else None
    )
    patients["ZIP3"] = (
        patients["ZIP"].where(patients["ZIP"].notna())
        .apply(lambda z: str(z)[:3] if pd.notna(z) else None)
    )
    patients = patients[patients["DEATHDATE"].isna()].copy()

    return {
        "patients": patients,
        "conditions": conditions,
        "observations": observations,
        "encounters": encounters,
        "procedures": procedures,
    }


def filter_data(
    data: dict[str, pd.DataFrame],
    age_group: str,
    gender: str,
    zip3: str,
) -> dict[str, pd.DataFrame]:
    """Return a copy of data with all DataFrames filtered to the selected patient subset."""
    pts = data["patients"].copy()
    if age_group != "All":
        pts = pts[pts["AGE_GROUP"] == age_group]
    if gender != "All":
        pts = pts[pts["GENDER"] == gender]
    if zip3 != "All":
        pts = pts[pts["ZIP3"] == zip3]

    ids = set(pts["Id"])
    return {
        "patients": pts,
        "conditions": data["conditions"][data["conditions"]["PATIENT"].isin(ids)].copy(),
        "observations": data["observations"][data["observations"]["PATIENT"].isin(ids)].copy(),
        "encounters": data["encounters"][data["encounters"]["PATIENT"].isin(ids)].copy(),
        "procedures": data["procedures"][data["procedures"]["PATIENT"].isin(ids)].copy(),
    }
