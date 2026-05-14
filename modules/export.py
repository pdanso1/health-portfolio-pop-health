from __future__ import annotations
import html as _html
import pandas as pd
from datetime import date


def generate_report(
    cohort_name: str,
    filter_desc: str,
    patients: pd.DataFrame,
    prevalence_df: pd.DataFrame,
    care_gaps: dict,
    risk_df: pd.DataFrame,
) -> str:
    cohort_safe = _html.escape(cohort_name)
    filter_safe = _html.escape(filter_desc)
    today = date.today().isoformat()
    total = len(patients)

    age_dist = patients["AGE_GROUP"].value_counts().reindex(
        ["18-34", "35-49", "50-64", "65+"], fill_value=0
    )
    gender_dist = patients["GENDER"].value_counts()
    top5 = prevalence_df.head(5)
    risk_dist = risk_df["Tier"].value_counts().reindex(["High", "Medium", "Low"], fill_value=0)

    def age_rows():
        return "".join(f"<tr><td>{g}</td><td>{c}</td></tr>" for g, c in age_dist.items())

    def gender_rows():
        return "".join(f"<tr><td>{g}</td><td>{c}</td></tr>" for g, c in gender_dist.items())

    def prev_rows():
        return "".join(
            f"<tr><td>{r['Condition']}</td><td>{r['Count']}</td>"
            f"<td>{r['Prevalence (%)']:.1f}</td>"
            f"<td>{r['CDC Benchmark (%)'] if pd.notna(r['CDC Benchmark (%)']) else 'N/A'}</td></tr>"
            for _, r in top5.iterrows()
        )

    def gap_rows():
        rag_label = {"red": "🔴 HIGH", "amber": "🟡 MODERATE", "green": "🟢 LOW", "n/a": "— N/A"}
        return "".join(
            f"<tr><td>{g['name']}</td><td>{g['gap_rate']:.1f}%</td>"
            f"<td>{g['gap_count']}/{g['eligible_count']}</td>"
            f"<td>{rag_label.get(g['rag'], g['rag'])}</td></tr>"
            for g in care_gaps.values()
        )

    def risk_rows():
        n = len(risk_df)
        return "".join(
            f"<tr><td>{tier}</td><td>{cnt}</td>"
            f"<td>{round(cnt / n * 100, 1) if n > 0 else 0}%</td></tr>"
            for tier, cnt in risk_dist.items()
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Population Health Summary</title>
  <style>
    body{{font-family:Arial,sans-serif;max-width:900px;margin:40px auto;color:#222;line-height:1.5}}
    h1{{color:#00B4D8;margin-bottom:4px}}
    h2{{color:#444;border-bottom:2px solid #00B4D8;padding-bottom:4px;margin-top:32px}}
    table{{border-collapse:collapse;width:100%;margin-top:12px}}
    th{{background:#00B4D8;color:#fff;padding:8px 12px;text-align:left}}
    td{{padding:7px 12px;border-bottom:1px solid #eee}}
    .meta{{color:#666;font-size:.9em}}
  </style>
</head>
<body>
  <h1>Population Health Summary Report</h1>
  <p class="meta"><strong>Generated:</strong> {today} &nbsp;|&nbsp; <strong>Cohort:</strong> {cohort_safe} &nbsp;|&nbsp; <strong>Filters:</strong> {filter_safe}</p>

  <h2>Population Snapshot</h2>
  <p>Total patients in filtered cohort: <strong>{total:,}</strong></p>
  <table><tr><th>Age Group</th><th>Count</th></tr>{age_rows()}</table>
  <table style="margin-top:8px"><tr><th>Gender</th><th>Count</th></tr>{gender_rows()}</table>

  <h2>Top 5 Conditions by Prevalence</h2>
  <table>
    <tr><th>Condition</th><th>Count</th><th>Prevalence&nbsp;(%)</th><th>CDC Benchmark&nbsp;(%)</th></tr>
    {prev_rows()}
  </table>

  <h2>Care Gap Summary</h2>
  <table>
    <tr><th>Care Gap</th><th>Gap Rate</th><th>Patients (gap/eligible)</th><th>Status</th></tr>
    {gap_rows()}
  </table>

  <h2>Risk Stratification</h2>
  <table>
    <tr><th>Tier</th><th>Patients</th><th>% of Population</th></tr>
    {risk_rows()}
  </table>
</body>
</html>"""
