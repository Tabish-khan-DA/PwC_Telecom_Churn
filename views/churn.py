import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from queries.churn import get_churned_customer_records, get_churn_rate_records
from components.charts import section_heading
from components.kpi_cards import kpi_card


SERVICE_FIELDS = {
    "PhoneService": "Phone Service",
    "MultipleLines": "Multiple Lines",
    "InternetService": "Internet Service",
    "OnlineSecurity": "Online Security",
    "OnlineBackup": "Online Backup",
    "DeviceProtection": "Device Protection",
    "TechSupport": "Tech Support",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming Movies",
}

ADD_ON_FIELDS = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
CONTRACT_COLORS = {
    "Month-to-month": "#6586D8",
    "One year": "#A58AE4",
    "Two year": "#42A783",
}


def display_panel_chart(title, caption, fig, height=360):
    with st.container(border=True):
        section_heading(title, caption)
        fig.update_layout(
            height=height,
            margin=dict(l=15, r=25, t=20, b=45),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#77788D", size=11),
        )
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False},
        )


def display_category_values(series, column):
    if column == "SeniorCitizen":
        return series.replace({
            0: "Non-senior citizens",
            1: "Senior citizens",
            "0": "Non-senior citizens",
            "1": "Senior citizens",
        })
    return series


def make_category_summary(data, column, label):
    values = display_category_values(data[column], column)
    result = (
        values
        .fillna("Missing")
        .value_counts(dropna=False)
        .rename_axis(label)
        .reset_index(name="Churned customers")
    )
    result["Share of churned customers (%)"] = (
        result["Churned customers"] / len(data) * 100
    ).round(2)
    return result



def make_churn_rate_summary(data, column, label):
    working = data[[column, "Churn"]].copy()
    # Convert categorical columns before filling nulls; "Missing" may not be
    # an existing category in pandas Categorical data.
    working[column] = display_category_values(working[column], column)
    working[column] = working[column].astype("object").where(
        working[column].notna(), "Missing"
    ).astype(str)
    summary = working.groupby(column).agg(
        total_customers=("Churn", "size"),
        churned_customers=("Churn", lambda values: values.eq("Yes").sum()),
    ).reset_index().rename(columns={
        column: label,
        "total_customers": "Total customers",
        "churned_customers": "Churned customers",
    })
    summary["Churn rate (%)"] = (
        summary["Churned customers"] / summary["Total customers"] * 100
    ).round(2)
    return summary.sort_values("Churn rate (%)", ascending=False)


def render_churn_rate_chart(data, column, label):
    summary = make_churn_rate_summary(data, column, label)
    chart = px.bar(
        summary, x="Churn rate (%)", y=label, orientation="h",
        text="Churn rate (%)",
        custom_data=["Churned customers", "Total customers"],
        color_discrete_sequence=["#DC6B79"],
    )
    chart.update_traces(
        texttemplate="%{x:.1f}%", textposition="outside", cliponaxis=False,
        hovertemplate=(
            label + ": %{y}<br>Churn rate: %{x:.2f}%<br>"
            "Churned customers: %{customdata[0]:,}<br>"
            "Total customers in segment: %{customdata[1]:,}<extra></extra>"
        ),
    )
    chart.update_layout(
        xaxis_title="Churn rate (%)", yaxis_title=label,
        xaxis=dict(ticksuffix="%", showgrid=True, zeroline=False),
        yaxis=dict(autorange="reversed", showgrid=False), showlegend=False,
    )
    return summary, chart


def render_churn():
    section_heading(
        "Churn Analysis",
        "Understand the profile, services, contracts and billed charges of customers who left the company.",
    )

    churned = get_churned_customer_records().copy()
    all_customers = get_churn_rate_records().copy()
    total_churned = len(churned)

    if total_churned == 0:
        st.warning("No churned customer records were returned.")
        return

    # -----------------------------------------------------
    # PREPARE CUSTOMER-LEVEL MEASURES
    # -----------------------------------------------------

    all_customers["TotalCharges"] = pd.to_numeric(all_customers["TotalCharges"], errors="coerce")
    all_customers["MonthlyCharges"] = pd.to_numeric(all_customers["MonthlyCharges"], errors="coerce")
    all_customers["tenure"] = pd.to_numeric(all_customers["tenure"], errors="coerce")
    churned["TotalCharges"] = pd.to_numeric(churned["TotalCharges"], errors="coerce")
    churned["MonthlyCharges"] = pd.to_numeric(churned["MonthlyCharges"], errors="coerce")
    churned["tenure"] = pd.to_numeric(churned["tenure"], errors="coerce")

    service_flags = pd.DataFrame(index=churned.index)
    service_flags["Phone Service"] = churned["PhoneService"].eq("Yes")
    service_flags["Multiple Lines"] = churned["MultipleLines"].eq("Yes")
    service_flags["Internet Service"] = churned["InternetService"].isin(["DSL", "Fiber optic"])
    for field in ADD_ON_FIELDS:
        service_flags[SERVICE_FIELDS[field]] = churned[field].eq("Yes")

    # Multiple Lines is a feature of Phone Service, not a separate base service.
    # It is included in adoption and co-occurrence analysis, but excluded from
    # the count of distinct service categories to avoid double-counting phone.
    distinct_service_flags = service_flags.drop(columns=["Multiple Lines"])
    active_service_count = distinct_service_flags.sum(axis=1)

    # Each churned customer is assigned to one exact combination of services.
    combination_labels = service_flags.apply(
        lambda row: " + ".join(row.index[row.values].tolist()) if row.any() else "No listed services",
        axis=1,
    )
    combination_df = (
        combination_labels.value_counts()
        .rename_axis("Service combination")
        .reset_index(name="Churned customers")
    )
    combination_df["Share of churned customers (%)"] = (
        combination_df["Churned customers"] / total_churned * 100
    ).round(2)

    average_tenure = churned["tenure"].mean()
    median_tenure = churned["tenure"].median()
    average_monthly = churned["MonthlyCharges"].mean()
    median_monthly = churned["MonthlyCharges"].median()
    total_billed = churned["TotalCharges"].sum()
    average_billed = churned["TotalCharges"].mean()

    # -----------------------------------------------------
    # EXECUTIVE CHURNED-CUSTOMER SNAPSHOT
    # -----------------------------------------------------

    st.markdown("### Churned Customer Snapshot")
    kpi_columns = st.columns(4)
    kpi_definitions = [
        (
            "Churned Customers",
            f"{total_churned:,}",
            "Number of customers who left",
            "♙",
            "#DC6B79",
            "#FCECEF",
        ),
        (
            "Average Tenure",
            f"{average_tenure:.1f} months",
            f"Median tenure: {median_tenure:.1f} months",
            "◷",
            "#6586D8",
            "#EAF0FF",
        ),
        (
            "Average Monthly Charge",
            f"${average_monthly:,.2f}",
            f"Median: ${median_monthly:,.2f}",
            "↻",
            "#A58AE4",
            "#F1ECFF",
        ),
        (
            "Total Billed Charges",
            f"${total_billed:,.0f}",
            f"Average per churned customer: ${average_billed:,.2f}",
            "◇",
            "#E8A06C",
            "#FFF1E7",
        ),
    ]
    for column, definition in zip(kpi_columns, kpi_definitions):
        with column:
            kpi_card(*definition)

    missing_total_charges = int(churned["TotalCharges"].isna().sum())
    st.caption(
        f"Churned customer records: {total_churned:,} · "
        f"Missing TotalCharges values: {missing_total_charges:,} · "
        "Percentages below represent the share of churned customers unless stated otherwise."
    )

    # -----------------------------------------------------
    # ACTUAL CHURN RATES — FULL POPULATION DENOMINATORS
    # -----------------------------------------------------

    st.markdown("### Actual Churn Rates by Customer Segment")
    st.caption(
        "These rates use all customers in each segment as the denominator: "
        "churned customers in the segment divided by all customers in the segment."
    )

    all_customers["Household combination"] = (
        "Partner: " + all_customers["Partner"].fillna("Missing").astype(str)
        + " · Dependents: " + all_customers["Dependents"].fillna("Missing").astype(str)
    )

    rate_dimensions = [
        ("Contract", "Contract type"),
        ("Household combination", "Household combination"),
        ("gender", "Gender"),
        ("SeniorCitizen", "Senior citizen status"),
        ("Partner", "Partner status"),
        ("Dependents", "Dependent status"),
        ("InternetService", "Internet service"),
        ("PhoneService", "Phone service"),
        ("MultipleLines", "Multiple lines"),
        ("OnlineSecurity", "Online security"),
        ("OnlineBackup", "Online backup"),
        ("DeviceProtection", "Device protection"),
        ("TechSupport", "Tech support"),
        ("StreamingTV", "Streaming TV"),
        ("StreamingMovies", "Streaming movies"),
        ("PaperlessBilling", "Paperless billing"),
        ("PaymentMethod", "Payment method"),
    ]
    rate_summaries = {}
    rate_columns = st.columns(2)
    for idx, (field, label) in enumerate(rate_dimensions):
        summary, chart = render_churn_rate_chart(all_customers, field, label)
        rate_summaries[label] = summary
        with rate_columns[idx % 2]:
            display_panel_chart(
                "Churn Rate by " + label,
                "Percentage of customers in each segment who churned. Hover to see the churned and total customer counts.",
                chart,
                height=max(300, min(440, 220 + len(summary) * 34)),
            )

    all_customers["Monthly charge band"] = pd.cut(
        all_customers["MonthlyCharges"],
        bins=[-float("inf"), 30, 50, 70, 90, 110, float("inf")],
        labels=["Under $30", "$30–$49.99", "$50–$69.99", "$70–$89.99", "$90–$109.99", "$110+"],
        right=False,
    )
    all_customers["Cumulative billed charge band"] = pd.cut(
        all_customers["TotalCharges"],
        bins=[-float("inf"), 500, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, float("inf")],
        labels=["Under $500", "$500–$999", "$1,000–$1,999", "$2,000–$2,999",
                "$3,000–$3,999", "$4,000–$4,999", "$5,000–$5,999",
                "$6,000–$6,999", "$7,000–$7,999", "$8,000–$8,999", "$9,000+"],
        right=False,
    )
    all_customers["Tenure band"] = pd.cut(
        all_customers["tenure"],
        bins=[-1, 6, 12, 24, 36, 48, 60, 72],
        labels=["0–6 months", "7–12 months", "13–24 months", "25–36 months",
                "37–48 months", "49–60 months", "61–72 months"],
    )
    for field, label in [
        ("Monthly charge band", "Monthly charge band"),
        ("Cumulative billed charge band", "Cumulative billed charge band"),
        ("Tenure band", "Tenure band"),
    ]:
        summary, chart = render_churn_rate_chart(all_customers, field, label)
        rate_summaries[label] = summary
        display_panel_chart(
            "Churn Rate by " + label,
            "Churned customers divided by all customers in this segment.",
            chart,
            height=360,
        )

    with st.expander("All segment churn-rate tables"):
        for label, summary in rate_summaries.items():
            st.markdown("**" + label + "**")
            st.table(summary)

    # -----------------------------------------------------
    # DEMOGRAPHICS
    # -----------------------------------------------------

    st.markdown("### 1. Demographic Profile")

    demographic_frames = []
    for field, label in [
        ("gender", "Gender"),
        ("SeniorCitizen", "Senior citizen status"),
        ("Partner", "Partner status"),
        ("Dependents", "Dependent status"),
    ]:
        frame = make_category_summary(churned, field, label)
        demographic_frames.append(frame)

    demographic_columns = st.columns(2)
    for idx, (field, label) in enumerate([
        ("gender", "Gender"),
        ("SeniorCitizen", "Senior Citizen Status"),
        ("Partner", "Partner Status"),
        ("Dependents", "Dependent Status"),
    ]):
        summary = make_category_summary(churned, field, label)
        chart = px.bar(
            summary,
            x=label,
            y="Churned customers",
            color=label,
            text="Churned customers",
            custom_data=["Share of churned customers (%)"],
            color_discrete_sequence=["#6586D8", "#A58AE4", "#E8A06C"],
        )
        chart.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                label + ": %{x}<br>"
                "Churned customers: %{y:,}<br>"
                "Share of all churned customers: %{customdata[0]:.2f}%"
                "<extra></extra>"
            ),
        )
        chart.update_layout(
            showlegend=False,
            xaxis_title=label,
            yaxis_title="Number of churned customers",
            yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
        )
        with demographic_columns[idx % 2]:
            display_panel_chart(
                "Churned Customers by " + label,
                "Number of customers who left, grouped by " + label.lower() + ". Percentages in the hover details show each group’s share of all churned customers.",
                chart,
                height=340,
            )

    churned["Household combination"] = (
        "Partner: " + churned["Partner"].fillna("Missing").astype(str)
        + " · Dependents: " + churned["Dependents"].fillna("Missing").astype(str)
    )
    household_summary = make_category_summary(churned, "Household combination", "Household combination")
    household_chart = px.bar(
        household_summary,
        x="Churned customers",
        y="Household combination",
        orientation="h",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#A58AE4"],
    )
    household_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Household: %{y}<br>"
            "Churned customers: %{x:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    household_chart.update_layout(
        xaxis_title="Number of churned customers",
        yaxis_title="Household composition",
        yaxis=dict(autorange="reversed", showgrid=False),
    )
    display_panel_chart(
        "Churned Customers by Household Composition",
        "Number of churned customers for each partner-and-dependent household group.",
        household_chart,
        height=350,
    )

    # -----------------------------------------------------
    # CONTRACT PROFILE
    # -----------------------------------------------------

    st.markdown("### 2. Contract Profile")

    contract_summary = make_category_summary(churned, "Contract", "Contract type")
    contract_summary["Contract type"] = pd.Categorical(
        contract_summary["Contract type"],
        categories=CONTRACT_ORDER,
        ordered=True,
    )
    contract_summary = contract_summary.sort_values("Contract type")

    contract_chart = px.bar(
        contract_summary,
        x="Contract type",
        y="Churned customers",
        color="Contract type",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_map=CONTRACT_COLORS,
        category_orders={"Contract type": CONTRACT_ORDER},
    )
    contract_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Contract: %{x}<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    contract_chart.update_layout(
        showlegend=False,
        xaxis_title="Contract type",
        yaxis_title="Churned customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Number of Churned Customers by Contract Type",
        "Counts customers who left in each contract group. This shows the composition of churned customers, not the percentage of each contract group that churned.",
        contract_chart,
        height=360,
    )

    # -----------------------------------------------------
    # SERVICE PROFILE
    # -----------------------------------------------------

    st.markdown("### 3. Service Profile")

    adoption_counts = service_flags.sum().sort_values(ascending=False)
    adoption_df = pd.DataFrame({
        "Service": adoption_counts.index,
        "Churned customers": adoption_counts.values,
    })
    adoption_df["Share of churned customers (%)"] = (
        adoption_df["Churned customers"] / total_churned * 100
    ).round(2)

    adoption_chart = px.bar(
        adoption_df,
        x="Churned customers",
        y="Service",
        orientation="h",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color="Service",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    adoption_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Service: %{y}<br>"
            "Churned customers with service: %{x:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    adoption_chart.update_layout(
        showlegend=False,
        xaxis_title="Number of churned customers",
        yaxis_title="Service",
        yaxis=dict(autorange="reversed", showgrid=False),
    )
    display_panel_chart(
        "Service Subscriptions Held by Churned Customers",
        "Number of churned customers who had each service when they left. A customer can appear in more than one service category.",
        adoption_chart,
        height=440,
    )

    internet_summary = make_category_summary(churned, "InternetService", "Internet service type")
    internet_chart = px.bar(
        internet_summary,
        x="Internet service type",
        y="Churned customers",
        color="Internet service type",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_map={"DSL": "#6586D8", "Fiber optic": "#A58AE4", "No": "#E8A06C"},
    )
    internet_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Internet service: %{x}<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    internet_chart.update_layout(
        showlegend=False,
        xaxis_title="Internet service type",
        yaxis_title="Churned customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )

    addon_rows = []
    internet_users = churned[churned["InternetService"].isin(["DSL", "Fiber optic"])]
    for internet_type in ["DSL", "Fiber optic"]:
        group = internet_users[internet_users["InternetService"] == internet_type]
        denominator = len(group)
        for field in ADD_ON_FIELDS:
            count = int(group[field].eq("Yes").sum())
            addon_rows.append({
                "Internet type": internet_type,
                "Service": SERVICE_FIELDS[field],
                "Churned customers": count,
                "Share within internet type (%)": round(100 * count / denominator, 2) if denominator else 0,
            })
    addon_df = pd.DataFrame(addon_rows)
    addon_chart = px.bar(
        addon_df,
        x="Share within internet type (%)",
        y="Service",
        color="Internet type",
        orientation="h",
        barmode="group",
        custom_data=["Churned customers"],
        color_discrete_map={"DSL": "#6586D8", "Fiber optic": "#A58AE4"},
    )
    addon_chart.update_traces(
        hovertemplate=(
            "Service: %{y}<br>"
            "Internet type: %{fullData.name}<br>"
            "Share within this internet type: %{x:.2f}%<br>"
            "Churned customers: %{customdata[0]:,}"
            "<extra></extra>"
        )
    )
    addon_chart.update_layout(
        xaxis_title="Share within internet type (%)",
        yaxis_title=None,
        yaxis=dict(showgrid=False),
    )

    left, right = st.columns(2)
    with left:
        display_panel_chart(
            "Churned Customers by Internet Service Type",
            "Number of churned customers with DSL, Fiber optic or no internet service.",
            internet_chart,
            height=350,
        )
    with right:
        display_panel_chart(
            "Add-on Service Adoption Among Churned DSL and Fiber Customers",
            "Percentage of churned DSL customers and churned Fiber optic customers who had each add-on service. Each internet type is calculated separately.",
            addon_chart,
            height=430,
        )

    service_count_df = (
        active_service_count.value_counts()
        .sort_index()
        .rename_axis("Number of active service categories")
        .reset_index(name="Churned customers")
    )
    service_count_df["Share of churned customers (%)"] = (
        service_count_df["Churned customers"] / total_churned * 100
    ).round(2)
    service_count_chart = px.bar(
        service_count_df,
        x="Number of active service categories",
        y="Churned customers",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#6586D8"],
    )
    service_count_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Active service categories: %{x}<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    service_count_chart.update_layout(
        xaxis_title="Number of active service categories",
        yaxis_title="Number of churned customers",
        xaxis=dict(dtick=1, showgrid=False),
    )
    display_panel_chart(
        "Churned Customers by Number of Active Service Categories",
        "Number of distinct active service categories held by each churned customer. Multiple Lines is excluded because it is a phone feature.",
        service_count_chart,
        height=350,
    )

    # -----------------------------------------------------
    # FINANCIAL PROFILE
    # -----------------------------------------------------

    st.markdown("### 4. Financial Profile")

    charge_band = pd.cut(
        churned["MonthlyCharges"],
        bins=list(range(0, 121, 10)) + [float("inf")],
        right=False,
        include_lowest=True,
    )
    monthly_distribution = (
        charge_band.value_counts(sort=False)
        .rename_axis("Monthly charge band")
        .reset_index(name="Churned customers")
    )
    monthly_distribution["Share of churned customers (%)"] = (
        monthly_distribution["Churned customers"] / total_churned * 100
    ).round(2)
    monthly_distribution["Monthly charge band"] = monthly_distribution["Monthly charge band"].astype(str)

    monthly_chart = px.bar(
        monthly_distribution,
        x="Monthly charge band",
        y="Churned customers",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#A58AE4"],
    )
    monthly_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Monthly charge: %{x}<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    monthly_chart.update_layout(
        xaxis_title="Monthly charge range ($)",
        yaxis_title="Number of churned customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )

    total_charge_band = pd.cut(
        churned["TotalCharges"],
        bins=[-0.01, 500, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, float("inf")],
        right=True,
    )
    lifetime_distribution = (
        total_charge_band.value_counts(sort=False)
        .rename_axis("Cumulative TotalCharges band")
        .reset_index(name="Churned customers")
    )
    lifetime_distribution["Share of churned customers (%)"] = (
        lifetime_distribution["Churned customers"] / total_churned * 100
    ).round(2)
    lifetime_distribution["Cumulative TotalCharges band"] = lifetime_distribution["Cumulative TotalCharges band"].astype(str)

    lifetime_chart = px.bar(
        lifetime_distribution,
        x="Cumulative TotalCharges band",
        y="Churned customers",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#42A783"],
    )
    lifetime_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Cumulative TotalCharges: %{x}<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    lifetime_chart.update_layout(
        xaxis_title="Cumulative billed amount range ($)",
        yaxis_title="Number of churned customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )

    left, right = st.columns(2)
    with left:
        display_panel_chart(
            "Churned Customers by Monthly Charge Amount",
            "Number of churned customers in each recorded monthly charge range.",
            monthly_chart,
            height=390,
        )
    with right:
        display_panel_chart(
            "Churned Customers by Cumulative Billed Charges",
            "Number of churned customers in each recorded lifetime billing range. TotalCharges is cumulative billing, not monthly revenue, profit or verified cash collected.",
            lifetime_chart,
            height=390,
        )

    charges_by_contract = (
        churned.groupby("Contract", dropna=False)
        .agg(
            churned_customers=("Contract", "size"),
            total_monthly_charges=("MonthlyCharges", "sum"),
            average_monthly_charge=("MonthlyCharges", "mean"),
            total_billed_charges=("TotalCharges", "sum"),
            average_total_charges=("TotalCharges", "mean"),
        )
        .reset_index()
        .rename(columns={"Contract": "Contract type"})
    )
    charges_by_contract["Share of churned customers (%)"] = (
        charges_by_contract["churned_customers"] / total_churned * 100
    ).round(2)
    charges_by_contract["Share of churned TotalCharges (%)"] = (
        charges_by_contract["total_billed_charges"] / total_billed * 100
    ).round(2) if total_billed else 0

    contract_charge_chart = px.bar(
        charges_by_contract,
        x="Contract type",
        y="total_billed_charges",
        color="Contract type",
        text="total_billed_charges",
        custom_data=["Share of churned customers (%)", "Share of churned TotalCharges (%)", "churned_customers"],
        color_discrete_map=CONTRACT_COLORS,
    )
    contract_charge_chart.update_traces(
        texttemplate="$%{y:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Contract: %{x}<br>"
            "Cumulative billed charges: $%{y:,.2f}<br>"
            "Churned customers: %{customdata[2]:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%<br>"
            "Share of churned-customer TotalCharges: %{customdata[1]:.2f}%"
            "<extra></extra>"
        ),
    )
    contract_charge_chart.update_layout(
        showlegend=False,
        xaxis_title="Contract type",
        yaxis_title="Total cumulative billed charges ($)",
        yaxis=dict(tickprefix="$", tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Total Cumulative Billed Charges from Churned Customers by Contract",
        "Sum of recorded lifetime TotalCharges for customers who churned, grouped by contract type. This is cumulative billing, not profit or cash collected.",
        contract_charge_chart,
        height=380,
    )

    payment_summary = make_category_summary(churned, "PaymentMethod", "Payment method")
    payment_chart = px.bar(
        payment_summary,
        x="Churned customers",
        y="Payment method",
        orientation="h",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#6586D8"],
    )
    payment_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Payment method: %{y}<br>"
            "Churned customers: %{x:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    payment_chart.update_layout(
        xaxis_title="Churned customers",
        yaxis_title=None,
        yaxis=dict(autorange="reversed", showgrid=False),
    )
    display_panel_chart(
        "Churned Customers by Payment Method",
        "Number of customers who churned in each recorded payment-method category.",
        payment_chart,
        height=360,
    )

    # -----------------------------------------------------
    # TENURE PROFILE
    # -----------------------------------------------------

    st.markdown("### 5. Tenure Before Churn")

    tenure_bins = [-1, 6, 12, 24, 36, 48, 60, 72]
    tenure_labels = ["0–6", "7–12", "13–24", "25–36", "37–48", "49–60", "61–72"]
    tenure_band = pd.cut(churned["tenure"], bins=tenure_bins, labels=tenure_labels)
    tenure_summary = (
        tenure_band.value_counts(sort=False)
        .rename_axis("Tenure before churn (months)")
        .reset_index(name="Churned customers")
    )
    tenure_summary["Share of churned customers (%)"] = (
        tenure_summary["Churned customers"] / total_churned * 100
    ).round(2)

    tenure_chart = px.bar(
        tenure_summary,
        x="Tenure before churn (months)",
        y="Churned customers",
        text="Churned customers",
        custom_data=["Share of churned customers (%)"],
        color_discrete_sequence=["#DC6B79"],
    )
    tenure_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Tenure: %{x} months<br>"
            "Churned customers: %{y:,}<br>"
            "Share of churned customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    tenure_chart.update_layout(
        xaxis_title="Customer tenure when they left (months)",
        yaxis_title="Number of churned customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Churned Customers by Customer Tenure at Departure",
        "Number of churned customers by the number of months they had been with the company when they left. This describes the churned population; it is not a churn rate.",
        tenure_chart,
        height=380,
    )

    # -----------------------------------------------------
    # DETAIL TABLES
    # -----------------------------------------------------

    st.markdown("### Management Detail")

    with st.expander("Demographic and household detail"):
        st.table(household_summary)
        for label, frame in zip(
            ["Gender", "Senior citizen status", "Partner status", "Dependent status"],
            demographic_frames,
        ):
            st.markdown(f"**{label}**")
            st.table(frame)

    with st.expander("Contract detail"):
        st.table(contract_summary)

    with st.expander("Service adoption detail"):
        st.table(adoption_df)

    with st.expander("All service combinations among churned customers"):
        st.caption(
            "This table lists every distinct combination of active services found among churned customers; it is not limited to the top combinations. "
            "Each churned customer is assigned to one exact combination. The percentage is the share of all churned customers represented by that combination."
        )
        st.table(combination_df)

    with st.expander("Internet add-on detail"):
        st.dataframe(addon_df, width="stretch", hide_index=True)

    with st.expander("Financial detail by contract"):
        st.dataframe(charges_by_contract, width="stretch", hide_index=True)

    with st.expander("Payment method detail"):
        st.table(payment_summary)

    with st.expander("Tenure detail"):
        st.table(tenure_summary)

    st.info(
        "The detailed customer profile uses churned customers only (Churn = 'Yes'). "
        "The actual segment churn-rate section uses all customers only to calculate each segment denominator: "
        "churned customers in the segment divided by all customers in that segment. "
        "Other percentages describe the composition of the churned-customer population. "
        "MonthlyCharges is the customer's recorded monthly charge; "
        "TotalCharges is cumulative recorded billing. These fields do not measure profit "
        "or verified cash collected. The dataset does not provide a churn reason, so "
        "these breakdowns describe who left and what they had, not why each person left."
    )
