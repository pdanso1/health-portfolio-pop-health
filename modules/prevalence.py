from __future__ import annotations
import pandas as pd

SNOMED_CONDITIONS: dict[str, int] = {
    "Type 2 Diabetes":        44054006,
    "Hypertension":           59621000,
    "COPD":                   13645005,
    "Asthma":                195967001,
    "Chronic Kidney Disease": 709044004,
    "Coronary Heart Disease":  53741008,
    "Heart Failure":           84114007,
    "Obesity":               414916001,
    "Depression":              35489007,
    "Atrial Fibrillation":     49436004,
}

CDC_BENCHMARKS: dict[str, float] = {
    "Type 2 Diabetes":  11.3,
    "Hypertension":     48.1,
    "COPD":              6.2,
    "Asthma":            7.7,
    "Obesity":          41.9,
    "Depression":        8.3,
}


def compute_prevalence(patients: pd.DataFrame, conditions: pd.DataFrame) -> pd.DataFrame:
    """Return sorted DataFrame of condition prevalence vs CDC benchmarks."""
    total = len(patients)
    active = conditions[conditions["STOP"].isna()]

    rows = []
    for name, code in SNOMED_CONDITIONS.items():
        count = int(active[active["CODE"] == code]["PATIENT"].nunique())
        rows.append({
            "Condition": name,
            "Count": count,
            "Prevalence (%)": round(count / total * 100, 1) if total > 0 else 0.0,
            "CDC Benchmark (%)": CDC_BENCHMARKS.get(name),
        })

    return (
        pd.DataFrame(rows)
        .sort_values("Prevalence (%)", ascending=False)
        .reset_index(drop=True)
    )
