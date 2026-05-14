from __future__ import annotations
import pandas as pd
from datetime import timedelta

_SNOMED: dict[str, int | list[int]] = {
    "diabetes":      44054006,
    "hypertension":  59621000,
    "copd":          13645005,
    "heart_failure": 84114007,
    "ckd":           [431855005, 431856006, 433144002, 431857002, 46177005],
    "chd":           53741008,
}
_ALL_CHRONIC_CODES: set[int] = {
    44054006, 59621000, 13645005, 84114007,
    431855005, 431856006, 433144002, 431857002, 46177005, 53741008,
}
LOINC_BMI = "39156-5"


def _active_ids(conditions: pd.DataFrame) -> dict[str, set[str]]:
    """Return dict of condition_key -> set of patient IDs with active condition."""
    if conditions.empty or "STOP" not in conditions.columns:
        return {k: set() for k in _SNOMED}
    active = conditions[conditions["STOP"].isna()]
    result = {}
    for key, code in _SNOMED.items():
        codes = code if isinstance(code, list) else [code]
        result[key] = set(active[active["CODE"].isin(codes)]["PATIENT"])
    return result


def _enc_count_12m(encounters: pd.DataFrame, ref: pd.Timestamp) -> pd.Series:
    if encounters.empty:
        return pd.Series(dtype=int)
    cutoff = ref - timedelta(days=365)
    return encounters[encounters["START"] >= cutoff].groupby("PATIENT").size()


def _latest_bmi(observations: pd.DataFrame) -> pd.Series:
    if observations.empty:
        return pd.Series(dtype=float)
    bmi = observations[observations["CODE"].astype(str) == LOINC_BMI].copy()
    bmi["_val"] = pd.to_numeric(bmi["VALUE"], errors="coerce")
    bmi = bmi.dropna(subset=["_val"]).sort_values("DATE")
    return bmi.groupby("PATIENT")["_val"].last()


def compute_risk_scores(
    patients: pd.DataFrame,
    conditions: pd.DataFrame,
    encounters: pd.DataFrame,
    observations: pd.DataFrame,
) -> pd.DataFrame:
    ref = encounters["START"].max() if not encounters.empty else pd.Timestamp.now()
    if pd.isna(ref):
        ref = pd.Timestamp.now()

    active = _active_ids(conditions)
    enc_counts = _enc_count_12m(encounters, ref)
    bmi_map = _latest_bmi(observations)

    # Count unique active chronic conditions per patient
    if not conditions.empty and "STOP" in conditions.columns:
        chronic_active = conditions[conditions["STOP"].isna() & conditions["CODE"].isin(_ALL_CHRONIC_CODES)]
        chronic_count = chronic_active.groupby("PATIENT")["CODE"].nunique()
    else:
        chronic_count = pd.Series(dtype=int)

    rows = []
    for _, pt in patients.iterrows():
        pid = pt["Id"]
        age = float(pt["AGE"]) if pd.notna(pt.get("AGE")) else 0.0
        score = 0
        factors: list[str] = []

        if age >= 65:
            score += 2
            factors.append(f"Age {int(age)}")
        elif age >= 50:
            score += 1
            factors.append(f"Age {int(age)}")

        if pid in active["diabetes"]:
            score += 2
            factors.append("Diabetes")
        if pid in active["hypertension"]:
            score += 1
            factors.append("Hypertension")
        if pid in active["copd"] or pid in active["heart_failure"]:
            score += 2
            if pid in active["copd"]:
                factors.append("COPD")
            if pid in active["heart_failure"]:
                factors.append("Heart Failure")
        if pid in active["ckd"]:
            score += 2
            factors.append("CKD")
        if pid in active["chd"]:
            score += 2
            factors.append("Coronary Heart Disease")

        n_chronic = int(chronic_count.get(pid, 0))
        if n_chronic >= 3:
            score += 2
            factors.append(f"{n_chronic} active chronic conditions")

        if int(enc_counts.get(pid, 0) or 0) >= 5:
            score += 1
            factors.append("5+ encounters in 12 months")

        bmi = bmi_map.get(pid)
        if pd.notna(bmi) and bmi > 35:
            score += 1
            factors.append(f"BMI {float(bmi):.1f}")

        tier = "High" if score >= 6 else ("Medium" if score >= 3 else "Low")
        why = ", ".join(factors) if factors else "No significant risk factors"

        rows.append({
            "Patient ID": pid,
            "Age": int(age) if pd.notna(pt.get("AGE")) else None,
            "Gender": pt.get("GENDER", ""),
            "Score": score,
            "Tier": tier,
            "Contributing Factors": why,
        })

    return pd.DataFrame(rows).sort_values("Score", ascending=False).reset_index(drop=True)
