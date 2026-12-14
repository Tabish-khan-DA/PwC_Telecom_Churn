import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

from queries.statistical_analysis import get_statistical_records
from components.charts import section_heading
from components.kpi_cards import kpi_card


CATEGORICAL_FIELDS = [
    "Contract", "OnlineSecurity", "TechSupport", "InternetService",
    "PaymentMethod", "OnlineBackup", "DeviceProtection",
    "StreamingMovies", "StreamingTV", "PaperlessBilling",
    "Dependents", "SeniorCitizen", "Partner", "MultipleLines",
    "PhoneService", "gender",
]

CONTINUOUS_FIELDS = ["tenure", "MonthlyCharges", "TotalCharges"]
COUNT_FIELDS = ["numAdminTickets", "numTechTickets"]
PALETTE = {
    "No": "#6586D8",
    "Yes": "#DC6B79",
    "accent": "#6586D8",
    "purple": "#A58AE4",
    "green": "#42A783",
    "orange": "#E58B45",
}


def _fdr_bh(p_values):
    """Benjamini-Hochberg adjusted p-values, preserving input order."""
    p = np.asarray(p_values, dtype=float)
    adjusted = np.full(p.shape, np.nan)
    valid = np.isfinite(p)
    values = p[valid]
    if not len(values):
        return adjusted
    order = np.argsort(values)
    ranked = values[order]
    corrected = ranked * len(ranked) / np.arange(1, len(ranked) + 1)
    corrected = np.minimum.accumulate(corrected[::-1])[::-1]
    restored = np.empty_like(corrected)
    restored[order] = np.minimum(corrected, 1.0)
    adjusted[valid] = restored
    return adjusted


def _cramers_v(table):
    """Bias-corrected Cramér's V for a contingency table."""
    values = np.asarray(table, dtype=float)
    n = values.sum()
    rows, cols = values.shape
    if n <= 1 or min(rows, cols) < 2:
        return np.nan
    chi2 = stats.chi2_contingency(values, correction=False)[0]
    phi2 = chi2 / n
    phi2_corrected = max(0, phi2 - ((cols - 1) * (rows - 1)) / (n - 1))
    rows_corrected = rows - ((rows - 1) ** 2) / (n - 1)
    cols_corrected = cols - ((cols - 1) ** 2) / (n - 1)
    denominator = min(cols_corrected - 1, rows_corrected - 1)
    return np.sqrt(phi2_corrected / denominator) if denominator > 0 else np.nan


def _holm_adjust(p_values):
    """Holm step-down adjusted p-values, preserving input order."""
    p = np.asarray(p_values, dtype=float)
    adjusted = np.full(p.shape, np.nan)
    valid = np.isfinite(p)
    values = p[valid]
    if not len(values):
        return adjusted
    order = np.argsort(values)
    ranked = values[order]
    corrected = ranked * (len(ranked) - np.arange(len(ranked)))
    corrected = np.maximum.accumulate(corrected)
    restored = np.empty_like(corrected)
    restored[order] = np.minimum(corrected, 1.0)
    adjusted[valid] = restored
    return adjusted


def _safe_p(value):
    if not np.isfinite(value):
        return "—"
    if value < 0.001:
        return f"{value:.2e}"
    return f"{value:.4f}"


def _panel(title, caption, figure, height=360):
    with st.container(border=True):
        section_heading(title, caption)
        figure.update_layout(
            height=height,
            margin=dict(l=15, r=25, t=20, b=45),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", size=11),
        )
        st.plotly_chart(figure, width="stretch")


def _prepare_data():
    data = get_statistical_records().copy()
    if data.empty:
        return data

    data = data[data["Churn"].isin(["Yes", "No"])].copy()
    for column in CONTINUOUS_FIELDS + COUNT_FIELDS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data["Churn_binary"] = data["Churn"].map({"No": 0, "Yes": 1})
    data["SeniorCitizen"] = data["SeniorCitizen"].replace({
        0: "Non-senior citizens", 1: "Senior citizens",
        "0": "Non-senior citizens", "1": "Senior citizens",
    })
    return data


def _categorical_results(data):
    rows = []
    for field in CATEGORICAL_FIELDS:
        values = data[field].astype("object").where(data[field].notna(), "[Missing]")
        table = pd.crosstab(values, data["Churn"])
        if table.shape[0] < 2 or table.shape[1] < 2:
            continue
        chi2, chi2_p, dof, expected = stats.chi2_contingency(table, correction=False)
        method, statistic, p_value = "Pearson chi-square", chi2, chi2_p
        if table.shape == (2, 2) and (expected < 5).any():
            statistic, p_value = stats.fisher_exact(table.to_numpy())
            method, dof = "Fisher exact", np.nan
        rows.append({
            "Variable": field,
            "Test": method,
            "Statistic": statistic,
            "df": dof,
            "p-value": p_value,
            "Cramér's V": _cramers_v(table.to_numpy()),
            "Minimum expected": expected.min(),
            "Customers": int(table.to_numpy().sum()),
        })
    result = pd.DataFrame(rows)
    if not result.empty:
        result["FDR-adjusted p"] = _fdr_bh(result["p-value"])
        result["Holm-adjusted p"] = _holm_adjust(result["p-value"])
        result = result.sort_values("Cramér's V", ascending=False)
    return result


def _continuous_results(data, fields):
    rows = []
    for field in fields:
        churned = data.loc[data["Churn"] == "Yes", field].dropna().to_numpy(dtype=float)
        retained = data.loc[data["Churn"] == "No", field].dropna().to_numpy(dtype=float)
        if len(churned) < 2 or len(retained) < 2:
            continue

        welch = stats.ttest_ind(churned, retained, equal_var=False)
        mann_whitney = stats.mannwhitneyu(
            churned, retained, alternative="two-sided", method="auto"
        )
        variance_yes = np.var(churned, ddof=1)
        variance_no = np.var(retained, ddof=1)
        standard_error = np.sqrt(variance_yes / len(churned) + variance_no / len(retained))
        degrees = (variance_yes / len(churned) + variance_no / len(retained)) ** 2 / (
            (variance_yes / len(churned)) ** 2 / (len(churned) - 1)
            + (variance_no / len(retained)) ** 2 / (len(retained) - 1)
        )
        critical = stats.t.ppf(0.975, degrees)
        difference = churned.mean() - retained.mean()
        ci_low = difference - critical * standard_error
        ci_high = difference + critical * standard_error
        pooled_sd = np.sqrt(
            ((len(churned) - 1) * variance_yes + (len(retained) - 1) * variance_no)
            / (len(churned) + len(retained) - 2)
        )
        hedges_g = difference / pooled_sd if pooled_sd else 0.0
        hedges_g *= 1 - (3 / (4 * (len(churned) + len(retained)) - 9))
        rank_biserial = 2 * mann_whitney.statistic / (
            len(churned) * len(retained)
        ) - 1

        rows.append({
            "Variable": field,
            "Churned n": len(churned),
            "Retained n": len(retained),
            "Churned mean": churned.mean(),
            "Retained mean": retained.mean(),
            "Mean difference (Yes - No)": difference,
            "95% CI lower": ci_low,
            "95% CI upper": ci_high,
            "Hedges' g": hedges_g,
            "Welch p": welch.pvalue,
            "Mann–Whitney p": mann_whitney.pvalue,
            "Rank-biserial": rank_biserial,
            "Churned median": np.median(churned),
            "Retained median": np.median(retained),
        })
    result = pd.DataFrame(rows)
    if not result.empty:
        result["Welch FDR p"] = _fdr_bh(result["Welch p"])
        result["Welch Holm p"] = _holm_adjust(result["Welch p"])
        result["Mann–Whitney FDR p"] = _fdr_bh(result["Mann–Whitney p"])
        result["Mann–Whitney Holm p"] = _holm_adjust(result["Mann–Whitney p"])
    return result


def _correlation_results(data):
    rows = []
    for field in CONTINUOUS_FIELDS + COUNT_FIELDS:
        pair = data[[field, "Churn_binary"]].dropna()
        if len(pair) < 3 or pair[field].nunique() < 2:
            continue
        pearson = stats.pearsonr(pair[field], pair["Churn_binary"])
        spearman = stats.spearmanr(pair[field], pair["Churn_binary"])
        rows.extend([
            {"Variable": field, "Method": "Pearson", "Correlation": pearson.statistic, "p-value": pearson.pvalue, "Customers": len(pair)},
            {"Variable": field, "Method": "Spearman", "Correlation": spearman.statistic, "p-value": spearman.pvalue, "Customers": len(pair)},
        ])
    result = pd.DataFrame(rows)
    if not result.empty:
        result["FDR-adjusted p"] = np.nan
        result["Holm-adjusted p"] = np.nan
        for method in ["Pearson", "Spearman"]:
            mask = result["Method"].eq(method)
            result.loc[mask, "FDR-adjusted p"] = _fdr_bh(result.loc[mask, "p-value"])
            result.loc[mask, "Holm-adjusted p"] = _holm_adjust(result.loc[mask, "p-value"])
    return result


def render_statistical_analysis():
    data = _prepare_data()
    if data.empty:
        st.warning("No valid customer records were returned for statistical analysis.")
        return

    total = len(data)
    churned_n = int(data["Churn"].eq("Yes").sum())
    retained_n = int(data["Churn"].eq("No").sum())
    churn_rate = churned_n / total * 100 if total else 0

    categorical = _categorical_results(data)
    continuous = _continuous_results(data, CONTINUOUS_FIELDS)
    counts = _continuous_results(data, COUNT_FIELDS)
    correlations = _correlation_results(data)

    section_heading(
        "Statistical Evidence",
        "Population-level tests of association and group differences. All results use the full customer population, not a retained-only or churned-only subset.",
    )

    cards = [
        ("Customers analysed", f"{total:,}", "Valid churn outcomes", "♙", "#4F78D1", "#EAF0FF"),
        ("Churned customers", f"{churned_n:,}", "Churn = Yes", "↘", "#DC6B79", "#FCECEF"),
        ("Retained customers", f"{retained_n:,}", "Churn = No", "✓", "#42A783", "#E7F6EF"),
        ("Observed churn rate", f"{churn_rate:.1f}%", "Churned / all customers", "◈", "#E58B45", "#FFF1E4"),
    ]
    columns = st.columns(4)
    for column, card in zip(columns, cards):
        with column:
            kpi_card(*card)

    st.markdown("")
    categorical_count = int(
        (categorical["FDR-adjusted p"] < 0.05).sum()
    ) if not categorical.empty else 0
    continuous_count = int(
        (continuous["Welch FDR p"] < 0.05).sum()
    ) if not continuous.empty else 0
    count_significant = int(
        (counts["Mann–Whitney FDR p"] < 0.05).sum()
    ) if not counts.empty else 0

    summary_cols = st.columns(3)
    summary_cols[0].metric("Categorical associations", f"{categorical_count}/{len(categorical)}", "FDR-adjusted p < 0.05")
    summary_cols[1].metric("Continuous differences", f"{continuous_count}/{len(continuous)}", "Welch FDR p < 0.05")
    summary_cols[2].metric("Support-ticket differences", f"{count_significant}/{len(counts)}", "Mann–Whitney FDR p < 0.05")

    overview_tab, categorical_tab, numeric_tab, correlation_tab, adjusted_tab, methods_tab = st.tabs([
        "Overview", "Categorical associations", "Numeric & support", "Correlations", "Adjusted logistic model", "Methods & limitations"
    ])

    with overview_tab:
        section_heading(
            "What stands out",
            "A concise reading of the inferential results. Statistical significance is considered alongside effect size.",
        )
        if not categorical.empty:
            strongest = categorical.iloc[0]
            strongest_effect = strongest["Cramér's V"]
            strongest_p = _safe_p(strongest["FDR-adjusted p"])
            st.markdown(
                f"**Largest categorical association:** {strongest['Variable']} "
                f"(Cramér's V = {strongest_effect:.3f}; FDR-adjusted p = {strongest_p})."
            )
        if not continuous.empty:
            tenure = continuous.loc[continuous["Variable"] == "tenure"]
            if not tenure.empty:
                row = tenure.iloc[0]
                direction = "lower" if row["Mean difference (Yes - No)"] < 0 else "higher"
                st.markdown(
                    f"**Tenure:** churned customers have a {direction} mean tenure than retained customers "
                    f"(mean difference = {row['Mean difference (Yes - No)']:.2f} months; "
                    f"95% CI {row['95% CI lower']:.2f} to {row['95% CI upper']:.2f})."
                )
        if not correlations.empty:
            ticket = correlations.loc[correlations["Variable"] == "numTechTickets"]
            if not ticket.empty:
                pearson_row = ticket.loc[ticket["Method"] == "Pearson"].iloc[0]
                spearman_row = ticket.loc[ticket["Method"] == "Spearman"].iloc[0]
                st.markdown(
                    f"**Technical support tickets:** Pearson r = {pearson_row['Correlation']:.2f}; "
                    f"Spearman rho = {spearman_row['Correlation']:.2f}. "
                    "Ticket timing must be checked before predictive use."
                )

        # Carry the notebook's most important adjusted-association interpretation
        # into the page overview; do not present the unadjusted correlation as causal.
        monthly_charge = correlations.loc[correlations["Variable"] == "MonthlyCharges"]
        if not monthly_charge.empty:
            pearson_charge = monthly_charge.loc[monthly_charge["Method"] == "Pearson", "Correlation"]
            spearman_charge = monthly_charge.loc[monthly_charge["Method"] == "Spearman", "Correlation"]
            if not pearson_charge.empty and not spearman_charge.empty:
                st.markdown(
                    f"**Monthly charges:** the unadjusted association with churn is "
                    f"positive (Pearson r = {pearson_charge.iloc[0]:.2f}; "
                    f"Spearman rho = {spearman_charge.iloc[0]:.2f}). The notebook's "
                    "staged logistic-regression analysis showed that the MonthlyCharges "
                    "coefficient changes after adjustment for customer and service "
                    "characteristics. The unadjusted relationship and adjusted odds ratio "
                    "answer different questions; this is not evidence that higher prices "
                    "reduce churn."
                )

        st.markdown(
            "**What the broader analysis adds:** the notebook also examines group "
            "distributions, category-level churn rates with Wilson confidence intervals, "
            "Welch and Mann–Whitney comparisons with effect sizes, Pearson and Spearman "
            "relationships, an adjusted logistic model, functional-form and collinearity "
            "diagnostics, influence/separation screens, and a focused "
            "MonthlyCharges × streaming-group interaction test."
        )
        st.caption(
            "Interpret these findings as associations in this customer snapshot. "
            "Support-ticket timing is not established, so ticket counts must not be "
            "treated as proven pre-churn predictors. TotalCharges is cumulative billing, "
            "not revenue or profit."
        )

        if not categorical.empty:
            plot_data = categorical.head(10).sort_values("Cramér's V")
            fig = px.bar(
                plot_data, x="Cramér's V", y="Variable", orientation="h",
                text=plot_data["Cramér's V"].map(lambda value: f"{value:.3f}"),
                color_discrete_sequence=[PALETTE["accent"]],
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_title="Bias-corrected Cramér's V", yaxis_title=None, showlegend=False)
            _panel(
                "Largest categorical effect sizes",
                "Ranks the strength of association, not the direction of churn. Category-level rates are available in the next tab.",
                fig, 390,
            )

        st.info(
            "These are observational associations. They do not establish why customers churned or prove that changing a feature would change churn."
        )

    with categorical_tab:
        section_heading(
            "Categorical predictors vs churn",
            "Pearson chi-square tests assess whether category distributions differ between churn outcomes. Cramér's V describes association magnitude.",
        )
        if categorical.empty:
            st.info("No categorical tests could be calculated.")
        else:
            display = categorical.copy()
            display["p-value"] = display["p-value"].map(_safe_p)
            display["FDR-adjusted p"] = display["FDR-adjusted p"].map(_safe_p)
            display["Holm-adjusted p"] = display["Holm-adjusted p"].map(_safe_p)
            st.dataframe(
                display[["Variable", "Test", "Statistic", "df", "Cramér's V", "p-value", "FDR-adjusted p", "Holm-adjusted p", "Minimum expected", "Customers"]],
                width="stretch", hide_index=True,
            )
            selected = st.selectbox(
                "Inspect churn rates by category",
                CATEGORICAL_FIELDS,
                index=CATEGORICAL_FIELDS.index("Contract"),
                key="stat_cat_field",
            )
            rate_data = data[[selected, "Churn"]].copy()
            rate_data[selected] = rate_data[selected].astype("object").where(
                rate_data[selected].notna(), "[Missing]"
            )
            rate_summary = rate_data.groupby(selected, dropna=False).agg(
                Customers=("Churn", "size"),
                Churned=("Churn", lambda values: values.eq("Yes").sum()),
            ).reset_index()
            rate_summary["Churn rate"] = rate_summary["Churned"] / rate_summary["Customers"]
            z = 1.959963984540054
            n = rate_summary["Customers"].to_numpy(dtype=float)
            p = rate_summary["Churn rate"].to_numpy(dtype=float)
            denominator = 1 + z**2 / n
            centre = (p + z**2 / (2 * n)) / denominator
            half = z * np.sqrt((p * (1 - p) / n) + z**2 / (4 * n**2)) / denominator
            rate_summary["95% CI lower (%)"] = np.maximum(0, centre - half) * 100
            rate_summary["95% CI upper (%)"] = np.minimum(1, centre + half) * 100
            rate_summary["Churn rate (%)"] = p * 100
            rate_summary["CI minus"] = rate_summary["Churn rate (%)"] - rate_summary["95% CI lower (%)"]
            rate_summary["CI plus"] = rate_summary["95% CI upper (%)"] - rate_summary["Churn rate (%)"]
            rate_summary = rate_summary.sort_values("Churn rate (%)", ascending=False)
            fig = px.bar(
                rate_summary, x="Churn rate (%)", y=selected, orientation="h",
                text=rate_summary["Churn rate (%)"].map(lambda value: f"{value:.1f}%"),
                custom_data=["Churned", "Customers", "95% CI lower (%)", "95% CI upper (%)"],
                error_x="CI plus", error_x_minus="CI minus",
                color_discrete_sequence=[PALETTE["orange"]],
            )
            fig.update_traces(
                textposition="outside", cliponaxis=False,
                hovertemplate=(
                    "Category: %{y}<br>Churn rate: %{x:.2f}%<br>"
                    "Churned: %{customdata[0]:,}<br>Total in category: %{customdata[1]:,}<br>"
                    "95% Wilson CI: %{customdata[2]:.1f}%–%{customdata[3]:.1f}%<extra></extra>"
                ),
            )
            fig.update_layout(xaxis_title="Churn rate (%)", yaxis_title=None, showlegend=False)
            _panel(
                f"Churn rate by {selected}",
                "Churn rate = churned customers in category / all customers in that category. This is not the category's share of all churned customers.",
                fig, 370,
            )
            st.dataframe(rate_summary.drop(columns=["Churn rate", "CI minus", "CI plus"]).rename(columns={selected: "Category"}), width="stretch", hide_index=True)

    with numeric_tab:
        section_heading(
            "Continuous variables: churned vs retained",
            "Welch's t-test compares means without assuming equal variances. Mann–Whitney U provides a complementary rank-based comparison.",
        )
        if not continuous.empty:
            chart_data = continuous.melt(
                id_vars="Variable",
                value_vars=["Churned mean", "Retained mean"],
                var_name="Customer group", value_name="Mean",
            )
            fig = px.bar(
                chart_data, x="Variable", y="Mean", color="Customer group", barmode="group",
                color_discrete_map={"Churned mean": PALETTE["Yes"], "Retained mean": PALETTE["No"]},
            )
            _panel("Mean comparison", "Mean values are shown in the original units: months for tenure and currency units for charges.", fig, 350)
            display = continuous.copy()
            for col in ["Welch p", "Welch FDR p", "Welch Holm p", "Mann–Whitney p", "Mann–Whitney FDR p", "Mann–Whitney Holm p"]:
                display[col] = display[col].map(_safe_p)
            st.dataframe(
                display[[
                    "Variable", "Churned n", "Retained n", "Churned mean", "Retained mean",
                    "Mean difference (Yes - No)", "95% CI lower", "95% CI upper",
                    "Hedges' g", "Welch p", "Welch FDR p", "Welch Holm p", "Mann–Whitney p",
                    "Mann–Whitney FDR p", "Mann–Whitney Holm p", "Churned median", "Retained median",
                ]],
                width="stretch", hide_index=True,
            )

        section_heading(
            "Support-ticket counts",
            "Ticket counts are zero-heavy. Compare the full distributions; equal medians do not mean the groups have identical ticket patterns.",
        )
        if not counts.empty:
            count_display = counts.copy()
            for col in ["Welch p", "Welch FDR p", "Mann–Whitney p", "Mann–Whitney FDR p"]:
                count_display[col] = count_display[col].map(_safe_p)
            st.dataframe(
                count_display[[
                    "Variable", "Churned n", "Retained n", "Churned mean", "Retained mean",
                    "Churned median", "Retained median", "Mean difference (Yes - No)",
                    "Welch FDR p", "Welch Holm p", "Mann–Whitney FDR p", "Mann–Whitney Holm p", "Rank-biserial",
                ]],
                width="stretch", hide_index=True,
            )
            count_field = st.selectbox("View ticket-count distribution", COUNT_FIELDS, key="stat_count_field")
            plot_data = data[["Churn", count_field]].dropna()
            fig = px.histogram(
                plot_data, x=count_field, color="Churn", barmode="overlay",
                histnorm="probability", opacity=0.65,
                color_discrete_map={"No": PALETTE["No"], "Yes": PALETTE["Yes"]},
            )
            fig.update_layout(xaxis_title=count_field, yaxis_title="Proportion within group")
            _panel(
                f"{count_field}: distribution by churn outcome",
                "Overlaid proportions compare distribution shape while accounting for the different group sizes.",
                fig, 350,
            )

    with correlation_tab:
        section_heading(
            "Numerical relationships with churn",
            "Pearson captures linear association; Spearman captures monotonic rank association. Churn is coded No = 0 and Yes = 1.",
        )
        if not correlations.empty:
            fig = px.bar(
                correlations, x="Correlation", y="Variable", color="Method",
                barmode="group", orientation="h",
                color_discrete_map={"Pearson": PALETTE["accent"], "Spearman": PALETTE["purple"]},
            )
            fig.update_layout(xaxis_title="Correlation with churn", yaxis_title=None, xaxis=dict(range=[-1, 1]))
            _panel("Correlation with churn", "Unadjusted Pearson and Spearman associations.", fig, 360)
            display = correlations.copy()
            display["p-value"] = display["p-value"].map(_safe_p)
            display["FDR-adjusted p"] = display["FDR-adjusted p"].map(_safe_p)
            display["Holm-adjusted p"] = display["Holm-adjusted p"].map(_safe_p)
            st.dataframe(display, width="stretch", hide_index=True)

        matrix_fields = CONTINUOUS_FIELDS + COUNT_FIELDS
        matrix = data[matrix_fields].corr(method="spearman")
        heatmap = go.Figure(data=go.Heatmap(
            z=matrix.to_numpy(), x=matrix.columns, y=matrix.index,
            zmin=-1, zmax=1, colorscale="RdBu", reversescale=True,
            text=np.round(matrix.to_numpy(), 2), texttemplate="%{text}",
            hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>",
        ))
        heatmap.update_layout(title="Spearman correlation among numeric predictors")
        _panel(
            "Predictor-to-predictor correlation",
            "Use this to identify overlapping information between numerical features. Correlation does not by itself establish harmful multicollinearity.",
            heatmap, 430,
        )


    with adjusted_tab:
        section_heading(
            "Adjusted associations with churn",
            "Logistic regression estimates the relationship with churn while accounting for the other included variables. Odds ratios are adjusted, not causal effects.",
        )
        model_fields = [
            "tenure", "MonthlyCharges", "gender", "SeniorCitizen", "Partner",
            "Dependents", "MultipleLines", "InternetService", "OnlineSecurity",
            "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
            "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
        ]
        model_data = data[["Churn"] + model_fields].copy()
        model_data["Churn_binary"] = model_data["Churn"].map({"No": 0, "Yes": 1})
        model_data["MultipleLines"] = model_data["MultipleLines"].replace({"No phone service": "No"})
        for field in ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]:
            model_data[field] = model_data[field].replace({"No internet service": "No"})
        model_data = model_data.dropna().copy()
        try:
            import statsmodels.formula.api as smf
            from patsy import dmatrices, bs
            from statsmodels.stats.outliers_influence import variance_inflation_factor
            from scipy.stats import chi2
            formula_terms = [
                "tenure", "MonthlyCharges", "C(gender)", "C(SeniorCitizen)",
                "C(Partner)", "C(Dependents)", "C(MultipleLines)",
                "C(InternetService)", "C(OnlineSecurity)", "C(OnlineBackup)",
                "C(DeviceProtection)", "C(TechSupport)", "C(StreamingTV)",
                "C(StreamingMovies)", "C(Contract)", "C(PaperlessBilling)",
                "C(PaymentMethod)",
            ]
            formula = "Churn_binary ~ " + " + ".join(formula_terms)
            _, x_design = dmatrices(formula, data=model_data, return_type="dataframe")
            if np.linalg.matrix_rank(x_design.to_numpy()) < x_design.shape[1]:
                raise ValueError("The adjusted-model design matrix is rank-deficient.")
            model_fit = smf.logit(formula, data=model_data).fit(method="lbfgs", disp=False, maxiter=1000)
            params = model_fit.params
            confidence = model_fit.conf_int()
            odds = pd.DataFrame({
                "Term": params.index,
                "Adjusted odds ratio": np.exp(params.values),
                "95% CI lower": np.exp(confidence[0].values),
                "95% CI upper": np.exp(confidence[1].values),
                "p-value": model_fit.pvalues.values,
            })
            odds = odds[odds["Term"] != "Intercept"].sort_values("p-value")
            odds["p-value"] = odds["p-value"].map(_safe_p)
            metric_cols = st.columns(3)
            metric_cols[0].metric("Complete-case customers", f"{int(model_fit.nobs):,}")
            metric_cols[1].metric("McFadden pseudo R²", f"{model_fit.prsquared:.3f}")
            metric_cols[2].metric("Converged", "Yes" if model_fit.mle_retvals.get("converged", False) else "No")
            st.caption("Adjusted odds ratios; numeric terms are per one-unit increase and categorical terms compare with their reference category.")
            st.dataframe(odds, width="stretch", hide_index=True)

            st.markdown("**Functional-form checks**")
            spline_rows = []
            for variable in ["tenure", "MonthlyCharges"]:
                spline_terms = [f"bs({term}, df=4, degree=3, include_intercept=False)" if term == variable else term for term in formula_terms]
                spline_formula = "Churn_binary ~ " + " + ".join(spline_terms)
                spline_fit = smf.logit(spline_formula, data=model_data).fit(method="lbfgs", disp=False, maxiter=1000)
                lr = max(0.0, 2 * (spline_fit.llf - model_fit.llf))
                df_delta = len(spline_fit.params) - len(model_fit.params)
                spline_rows.append({"Variable": variable, "LR statistic": lr, "df difference": df_delta, "Non-linearity p": chi2.sf(lr, df_delta) if df_delta > 0 else np.nan, "Converged": bool(spline_fit.mle_retvals.get("converged", False))})
            spline_display = pd.DataFrame(spline_rows)
            spline_display["Non-linearity p"] = spline_display["Non-linearity p"].map(_safe_p)
            st.dataframe(spline_display, width="stretch", hide_index=True)

            vif_rows = [{"Term": term, "VIF": variance_inflation_factor(x_design.to_numpy(), idx)} for idx, term in enumerate(x_design.columns) if term != "Intercept"]
            vif_table = pd.DataFrame(vif_rows).sort_values("VIF", ascending=False)
            with st.expander("Variance inflation factors"):
                st.dataframe(vif_table.round(2), width="stretch", hide_index=True)

            st.markdown("**MonthlyCharges sensitivity (same complete-case customers)**")
            staged = [
                ("MonthlyCharges only", "Churn_binary ~ MonthlyCharges"),
                ("Add tenure", "Churn_binary ~ MonthlyCharges + tenure"),
                ("Add contract and internet", "Churn_binary ~ MonthlyCharges + tenure + C(Contract) + C(InternetService)"),
                ("Full adjusted model", formula),
            ]
            rows = []
            for name, staged_formula in staged:
                fit = smf.logit(staged_formula, data=model_data).fit(method="lbfgs", disp=False, maxiter=1000)
                coef = fit.params["MonthlyCharges"]
                low, high = fit.conf_int().loc["MonthlyCharges"]
                rows.append({"Model": name, "OR per $10": np.exp(coef * 10), "95% CI lower": np.exp(low * 10), "95% CI upper": np.exp(high * 10), "p-value": _safe_p(fit.pvalues["MonthlyCharges"]), "Converged": bool(fit.mle_retvals.get("converged", False))})
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

            st.markdown("**MonthlyCharges × streaming-group interaction**")
            interaction_data = model_data.copy()
            interaction_data["streaming_group"] = np.select([
                interaction_data["StreamingTV"].eq("Yes") & interaction_data["StreamingMovies"].eq("Yes"),
                interaction_data["StreamingTV"].eq("Yes") & interaction_data["StreamingMovies"].eq("No"),
                interaction_data["StreamingTV"].eq("No") & interaction_data["StreamingMovies"].eq("Yes"),
            ], ["Both", "TV only", "Movies only"], default="Neither")
            covariates = ["tenure", "C(Contract)", "C(InternetService)", "C(gender)", "C(SeniorCitizen)", "C(Partner)", "C(Dependents)"]
            main_formula = "Churn_binary ~ MonthlyCharges + C(streaming_group) + " + " + ".join(covariates)
            interaction_formula = main_formula + " + MonthlyCharges:C(streaming_group)"
            main_fit = smf.logit(main_formula, data=interaction_data).fit(method="lbfgs", disp=False, maxiter=1000)
            interaction_fit = smf.logit(interaction_formula, data=interaction_data).fit(method="lbfgs", disp=False, maxiter=1000)
            lr_stat = max(0.0, 2 * (interaction_fit.llf - main_fit.llf))
            df_diff = len(interaction_fit.params) - len(main_fit.params)
            interaction_p = chi2.sf(lr_stat, df_diff) if df_diff > 0 else np.nan
            cols = st.columns(4)
            cols[0].metric("LR statistic", f"{lr_stat:.3f}")
            cols[1].metric("df", str(df_diff))
            cols[2].metric("Interaction p-value", _safe_p(interaction_p))
            cols[3].metric("Customers", f"{int(interaction_fit.nobs):,}")
            summary = interaction_data.groupby("streaming_group")["Churn_binary"].agg(Customers="size", Churned="sum", Churn_rate="mean").reset_index()
            summary["Churn rate (%)"] = summary["Churn_rate"] * 100
            st.dataframe(summary.drop(columns="Churn_rate"), width="stretch", hide_index=True)
            st.caption("The LR test compares a common MonthlyCharges slope with group-specific slopes. A non-significant result does not prove identical slopes. 'Neither' includes No internet service customers under the notebook's recoding.")

            try:
                influence = model_fit.get_influence()
                influence_table = influence.summary_frame()
                n_obs, n_params = int(model_fit.nobs), len(model_fit.params)
                cook_cutoff, leverage_cutoff = 4 / n_obs, 2 * n_params / n_obs
                st.caption(f"Influence screens: Cook's distance above 4/n = {int((influence_table['cooks_d'] > cook_cutoff).sum())}; leverage above 2p/n = {int((influence_table['hat_diag'] > leverage_cutoff).sum())}. These are review flags, not deletion rules.")
            except (AttributeError, NotImplementedError, KeyError):
                st.caption("Influence statistics are unavailable in this statsmodels version.")

            fitted_prob = model_fit.predict(model_data)
            st.caption(f"Extreme fitted probabilities: below 0.001 = {int((fitted_prob < 0.001).sum())}; above 0.999 = {int((fitted_prob > 0.999).sum())}. This is a separation warning screen.")

            st.warning("This inferential model excludes customerID, TotalCharges and ticket counts. Structural recoding combines No phone service with No and No internet service with No for add-ons. These are adjusted associations, not causal effects.")
        except ImportError:
            st.error("The adjusted model requires statsmodels. Install it in the project environment before using this tab.")
        except Exception as exc:
            st.error(f"The adjusted logistic model could not be estimated: {exc}")
            st.info("Check convergence, category levels, missing values and possible separation before interpreting the model.")

    with methods_tab:
        section_heading("Methods and interpretation", "The page uses the same analysis principles documented in the statistical notebook.")
        st.markdown(
            """
            - Categorical: Pearson chi-square (Fisher exact for sparse 2×2 tables), bias-corrected Cramér's V, BH-FDR and Holm adjustment.
            - Category churn rates: 95% Wilson confidence intervals.
            - Continuous and ticket-count comparisons: Welch mean differences with 95% confidence intervals, Hedges' g, Mann–Whitney U, rank-biserial effect, and separate BH-FDR and Holm adjustments.
            - Correlations: Pearson and Spearman coefficients, with separate BH-FDR and Holm adjustments.
            - Adjusted logistic regression: complete-case model with the same exclusions and structural recoding as the notebook; diagnostics include spline comparisons, VIF and influence/separation screens.
            - Sensitivity: staged MonthlyCharges models and the focused MonthlyCharges × streaming-group likelihood-ratio test.
            """
        )
        st.warning(
            "**Important limitations:** Statistical association is not causation. P-values do not measure effect size or business importance. The dataset is a customer snapshot and does not provide reliable event timestamps for support tickets; confirm that ticket information was available before the prediction point before using it in a predictive model. TotalCharges is cumulative recorded billing, not monthly revenue, profit or verified cash collection."
        )
        st.caption(
            "BH-FDR controls the expected proportion of false discoveries; Holm controls family-wise error. Both are applied within each displayed test family. Neither removes confounding or corrects for every possible analytical decision."
        )
