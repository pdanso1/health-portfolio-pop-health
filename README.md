# Population Health Dashboard

An interactive Streamlit application that demonstrates core population health management workflows — care gap identification, chronic condition surveillance, and patient risk stratification — using synthetic SYNTHEA patient data representing Minnesota and Massachusetts commercial-like populations.

This portfolio project was built to show how analytical methods used by health plan quality and care management teams can be applied end-to-end: from raw claims-adjacent data through HEDIS-aligned metrics to actionable patient-level outputs.

---

## Clinical Context

### What Population Health Management Is and Why It Matters to Health Plans

Population health management (PHM) is the practice of identifying, stratifying, and intervening on groups of patients to improve outcomes and reduce preventable utilization. For health plans like commercial insurers, Medicaid managed care organizations, and Medicare Advantage plans, PHM sits at the intersection of quality, cost, and member experience. Gaps in preventive care drive both worse outcomes and higher downstream costs — a member with uncontrolled diabetes who never receives a retinal exam is more likely to progress to costly complications. Health plans invest heavily in PHM programs because closing care gaps improves HEDIS scores, which affect Star Ratings, risk-adjusted revenue, and regulatory standing.

### How Care Gap Analysis Relates to HEDIS Quality Measures

HEDIS (Healthcare Effectiveness Data and Information Set), maintained by NCQA, is the dominant quality measurement framework in U.S. managed care. Health plans report HEDIS rates annually; these rates affect CMS Star Ratings for Medicare Advantage plans, state Medicaid quality bonuses, and commercial accreditation. A "care gap" is an instance where a member is eligible for a recommended service but has not received it within the measurement period — for example, a diabetic member who has not had an HbA1c test in the past year. Care gap registries are operationalized by care management teams who use them to prioritize outreach, close gaps before the measurement year ends, and document interventions. This dashboard implements four HEDIS-aligned gap definitions to illustrate how raw encounter and condition data translates into actionable quality registries.

### How Risk Stratification Is Used in Care Management Programs

Risk stratification is the process of segmenting a patient population into tiers — typically Low, Medium, and High — based on predicted likelihood of adverse events, high utilization, or care complexity. Health plans use risk scores to allocate care management resources: high-risk members are assigned to nurse care managers for intensive outreach; medium-risk members receive lighter-touch interventions like automated reminders; low-risk members are managed passively. Stratification models range from simple additive heuristics (similar to the scoring model in this app) to complex predictive models using claims, pharmacy, lab, and social determinants data. Actuarial teams also use risk scores to inform prospective risk adjustment and to flag members likely to breach cost thresholds. The contributing-factor transparency built into this dashboard reflects how care management programs need explainable scores — a nurse needs to understand *why* a member is high-risk, not just that they are.

### Why SYNTHEA Is a Credible Data Source for These Concepts

SYNTHEA is an open-source synthetic patient generator developed by MITRE Corporation and widely used in health informatics research. It generates realistic longitudinal patient records — including demographics, diagnoses (SNOMED-CT coded), encounters, medications, and immunizations — by simulating clinical pathways derived from real-world epidemiological rates. Because SYNTHEA data mirrors the structure of real EHR and claims data without containing any protected health information, it is the standard choice for demonstrating PHM analytics workflows in a privacy-safe way. Prevalence rates for chronic conditions in SYNTHEA populations are calibrated against published epidemiological sources, making comparisons to CDC NHANES benchmarks methodologically meaningful.

---

## Features

- **Dual Cohort Toggle** — Switch between a Minnesota cohort (~1,500 patients) and a Massachusetts cohort (~1,000 patients) to compare population-level metrics side by side, reflecting how health plans analyze regional or line-of-business variation.
- **Chronic Condition Prevalence** — Visualizes prevalence rates for 10 SNOMED-coded chronic conditions (including diabetes, hypertension, asthma, and depression) benchmarked against CDC NHANES national averages, highlighting where each synthetic population deviates from the national baseline.
- **Care Gap Identification** — Flags four HEDIS-aligned care gaps (diabetic HbA1c monitoring, blood pressure monitoring, annual wellness visit, and diabetic foot exam) with Red/Amber/Green (RAG) status indicators and patient-level drill-down to support outreach prioritization.
- **Patient Risk Stratification** — An additive scoring model assigns each patient a Low, Medium, or High risk tier based on condition burden, care gap count, and demographic factors, with plain-language contributing factors displayed per patient — mirroring how actuarial and care management teams communicate risk to clinical staff.
- **Exportable HTML Report** — One-click export of a formatted summary report containing cohort metrics, care gap counts, and risk tier distribution, suitable for sharing with non-technical stakeholders.

---

## Data Source

Patient data is generated by [SYNTHEA](https://github.com/synthetichealth/synthea), an open-source synthetic patient simulator developed by MITRE Corporation. All data is entirely synthetic — no real patient information is used or represented anywhere in this project.

---

## Technical Stack

Python 3.11 · Streamlit · Pandas · Plotly · Pytest

---

## Live Demo

[https://pdanso1-health-portfolio-pop-health.streamlit.app](https://pdanso1-health-portfolio-pop-health.streamlit.app)

---

## Local Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Running Tests

```bash
pytest -v
```
