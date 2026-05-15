from __future__ import annotations
import pandas as pd

SNOMED_CONDITIONS: dict[str, int | list[int]] = {
    "Type 2 Diabetes":        44054006,
    "Hypertension":           59621000,
    "COPD":                  185086009,
    "Asthma":                195967001,
    "Chronic Kidney Disease": [431855005, 431856006, 433144002, 431857002, 46177005],
    "Coronary Heart Disease": 414545008,
    "Heart Failure":          88805009,
    "Obesity":                [162864005, 408512008],
    "Depression":             [370143000, 36923009],
    "Atrial Fibrillation":     49436004,
}

CDC_BENCHMARKS: dict[str, float] = {
    "Type 2 Diabetes":        11.3,
    "Hypertension":           48.1,
    "COPD":                    6.2,
    "Asthma":                  7.7,
    "Obesity":                41.9,
    "Depression":              8.3,
    "Chronic Kidney Disease": 14.9,
    "Coronary Heart Disease":  6.7,
    "Heart Failure":           2.2,
    "Atrial Fibrillation":     2.0,
}


def compute_prevalence(patients: pd.DataFrame, conditions: pd.DataFrame) -> pd.DataFrame:
    """Return sorted DataFrame of condition prevalence vs CDC benchmarks."""
    total = len(patients)
    active = conditions[conditions["STOP"].isna()]

    rows = []
    for name, code in SNOMED_CONDITIONS.items():
        codes = code if isinstance(code, list) else [code]
        count = int(active[active["CODE"].isin(codes)]["PATIENT"].nunique())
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
