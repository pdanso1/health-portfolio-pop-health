"""Slice 100 patients from MN SYNTHEA data into data/sample/ for Streamlit Cloud."""
from pathlib import Path
import pandas as pd
import random

SRC = Path.home() / "synthea_data" / "csv" / "csv"
DST = Path(__file__).parent.parent / "data" / "sample"
DST.mkdir(parents=True, exist_ok=True)

N = 100
patients = pd.read_csv(SRC / "patients.csv")
sample = patients.sample(n=min(N, len(patients)), random_state=42)
sample_ids = set(sample["Id"])
sample.to_csv(DST / "patients.csv", index=False)
print(f"patients.csv: {len(sample)} rows")

for fname in ["conditions", "observations", "encounters", "procedures"]:
    df = pd.read_csv(SRC / f"{fname}.csv")
    filtered = df[df["PATIENT"].isin(sample_ids)]
    filtered.to_csv(DST / f"{fname}.csv", index=False)
    print(f"{fname}.csv: {len(filtered)} rows")

print("Sample data written to", DST)
