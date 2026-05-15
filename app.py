import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from data.loader import load_cohort, filter_data
from modules.prevalence import compute_prevalence
from modules.care_gaps import compute_care_gaps
from modules.risk_stratification import compute_risk_scores
from modules.export import generate_report

st.set_page_config(
    page_title="Population Health Dashboard",
    page_icon="favicon.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

BRAND = "#00B4D8"
TEMPLATE = "plotly_dark"

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🏥 Population Health Dashboard")
    st.caption("Synthetic Patient Data — SYNTHEA")
    st.divider()

    cohort_label = st.radio("Cohort", ["Minnesota", "Massachusetts"], horizontal=True)
    cohort_key = "mn" if cohort_label == "Minnesota" else "ma"

    age_group = st.selectbox("Age Group", ["All", "18-34", "35-49", "50-64", "65+"])
    gender_label = st.selectbox("Gender", ["All", "Male", "Female"])
    gender_code = {"All": "All", "Male": "M", "Female": "F"}[gender_label]

raw = load_cohort(cohort_key)

with st.sidebar:
    zip3_opts = ["All"] + sorted(raw["patients"]["ZIP3"].dropna().unique().tolist())
    zip3 = st.selectbox("ZIP Prefix (first 3 digits)", zip3_opts)

# ── Filter ───────────────────────────────────────────────────────────────────
data = filter_data(raw, age_group, gender_code, zip3)
patients = data["patients"]
conditions = data["conditions"]
observations = data["observations"]
encounters = data["encounters"]
procedures = data["procedures"]

n = len(patients)

st.markdown(f"## Population Health Dashboard — {cohort_label} Cohort")
st.caption(
    f"**{n:,} patients** · Age: {age_group} · Gender: {gender_label} · ZIP prefix: {zip3}"
)

if n == 0:
    st.warning("No patients match the selected filters. Adjust the sidebar to continue.")
    st.stop()

with st.spinner("Analysing population…"):
    gaps = compute_care_gaps(patients, conditions, observations, encounters, procedures)
    risk_df = compute_risk_scores(patients, conditions, encounters, observations)

tab_prev, tab_gaps, tab_risk, tab_export = st.tabs(
    ["📊 Prevalence", "🔍 Care Gaps", "⚠️ Risk Stratification", "📥 Export"]
)

# ── Tab 1: Prevalence ─────────────────────────────────────────────────────────
with tab_prev:
    st.subheader("Chronic Condition Prevalence")
    prev_df = compute_prevalence(patients, conditions)

    # Set x-axis range with 35% headroom so outside labels never get clipped
    max_x = max(prev_df["Prevalence (%)"].max(), prev_df["CDC Benchmark (%)"].max())
    x_range = [0, max_x * 1.35]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=prev_df["Condition"],
        x=prev_df["Prevalence (%)"],
        orientation="h",
        name="Cohort",
        marker_color=BRAND,
        text=prev_df.apply(lambda r: f"{r['Prevalence (%)']:.1f}% (n={r['Count']})", axis=1),
        textposition="outside",
        cliponaxis=False,
    ))
    bench = prev_df.dropna(subset=["CDC Benchmark (%)"])
    # CDC benchmarks shown as right-margin annotations only — no scatter markers
    # in data space, which always risk landing on bar text labels
    for _, row in bench.iterrows():
        fig.add_annotation(
            y=row["Condition"],
            x=1.01,
            xref="paper",
            yref="y",
            text=f"◆ {row['CDC Benchmark (%)']:.1f}%",
            showarrow=False,
            xanchor="left",
            font=dict(size=10, color="#FF6B6B"),
        )
    # Column header for the CDC margin labels
    fig.add_annotation(
        x=1.01, y=1.06,
        xref="paper", yref="paper",
        text="<b>CDC nat'l</b>",
        showarrow=False,
        xanchor="left",
        font=dict(size=10, color="#FF6B6B"),
    )
    fig.update_layout(
        template=TEMPLATE,
        xaxis=dict(title="Prevalence (%)", range=x_range),
        yaxis=dict(autorange="reversed"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=580,
        margin=dict(l=20, r=110, t=20, b=40),
        bargap=0.35,
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(prev_df, use_container_width=True, hide_index=True)

# ── Tab 2: Care Gaps ──────────────────────────────────────────────────────────
with tab_gaps:
    st.subheader("Care Gap Identification")
    summary = pd.DataFrame([{
        "Care Gap": g["name"],
        "Gap Rate (%)": g["gap_rate"],
        "With Gap": g["gap_count"],
        "Eligible": g["eligible_count"],
        "Status": g["rag"].upper(),
    } for g in gaps.values()])

    rag_colors = [
        "#e53935" if s == "RED" else "#fb8c00" if s == "AMBER" else "#43a047" if s == "GREEN" else "#888888"
        for s in summary["Status"]
    ]
    fig = go.Figure(go.Bar(
        x=summary["Care Gap"],
        y=summary["Gap Rate (%)"],
        marker_color=rag_colors,
        text=summary["Gap Rate (%)"].apply(lambda v: f"{v:.1f}%"),
        textposition="outside",
    ))
    fig.add_hline(y=20, line_dash="dash", line_color="#aaa",
                  annotation_text="20% reference", annotation_position="right")
    fig.update_layout(
        template=TEMPLATE,
        yaxis_title="Gap Rate (%)",
        xaxis_title="",
        height=380,
        margin=dict(t=20, b=60),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.markdown("#### Drill-down by Gap")
    rag_icon = {"red": "🔴", "amber": "🟡", "green": "🟢", "n/a": "⚪"}
    for g in gaps.values():
        icon = rag_icon.get(g["rag"], "⚪")
        label = f"{icon} {g['name']} — **{g['gap_rate']:.1f}%** ({g['gap_count']}/{g['eligible_count']} eligible)"
        with st.expander(label):
            if g["drill_down"].empty:
                st.success("No patients with this gap in the filtered cohort.")
            else:
                st.dataframe(g["drill_down"], use_container_width=True, hide_index=True)

# ── Tab 3: Risk Stratification ────────────────────────────────────────────────
with tab_risk:
    st.subheader("Patient Risk Stratification")
    tier_counts = risk_df["Tier"].value_counts().reindex(["High", "Medium", "Low"], fill_value=0)

    fig = go.Figure(go.Pie(
        labels=tier_counts.index.tolist(),
        values=tier_counts.values.tolist(),
        hole=0.55,
        marker_colors=["#e53935", "#fb8c00", "#43a047"],
        textinfo="label+percent",
    ))
    fig.update_layout(template=TEMPLATE, height=320, margin=dict(t=20, b=20))

    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.metric("🔴 High", int(tier_counts["High"]))
    with col3:
        st.metric("🟡 Medium", int(tier_counts["Medium"]))
    with col4:
        st.metric("🟢 Low", int(tier_counts["Low"]))

    st.markdown("#### Patient Detail")
    tier_filter = st.selectbox("Filter by tier", ["All", "High", "Medium", "Low"])
    display = risk_df if tier_filter == "All" else risk_df[risk_df["Tier"] == tier_filter]
    st.dataframe(display, use_container_width=True, hide_index=True)

# ── Tab 4: Export ─────────────────────────────────────────────────────────────
with tab_export:
    st.subheader("Exportable Summary Report")
    st.markdown(
        "Click **Generate Report** to produce an HTML summary of the current cohort and filters. "
        "Open it in any browser or print to PDF."
    )

    if st.button("Generate Report", type="primary"):
        with st.spinner("Building report…"):
            _prev = compute_prevalence(patients, conditions)
            filter_desc = f"Age: {age_group}, Gender: {gender_label}, ZIP: {zip3}"
            html = generate_report(cohort_label, filter_desc, patients, _prev, gaps, risk_df)

        st.download_button(
            label="⬇️ Download HTML Report",
            data=html,
            file_name=f"pop_health_{cohort_key}_{age_group}_{gender_label}.html".replace(" ", "_").lower(),
            mime="text/html",
        )
        st.success("Report ready. Click the button above to download.")
