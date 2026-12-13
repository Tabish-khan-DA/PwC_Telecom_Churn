import streamlit as st
import plotly.express as px

from queries.contracts import (
    get_contract_summary,
    get_contract_demographics,
    get_services_by_contract,
)
from components.charts import section_heading
from components.kpi_cards import kpi_card


CONTRACT_ORDER = [
    "Month-to-month",
    "One year",
    "Two year",
]

CONTRACT_COLORS = {
    "Month-to-month": "#6586D8",
    "One year": "#A58AE4",
    "Two year": "#42A783",
}

SEGMENT_ORDER = [
    "Male",
    "Female",
    "Senior male",
    "Senior female",
    "Non-senior male",
    "Non-senior female",
    "Senior",
    "Non-senior",
]


def display_panel_chart(title, caption, fig, height=360):
    with st.container(border=True):
        section_heading(title, caption)

        fig.update_layout(
            height=height,
            margin=dict(l=15, r=25, t=15, b=45),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#77788D", size=11),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0,
                title_text="",
            ),
        )

        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False},
        )


def render_contracts():

    section_heading(
        "Contract Analysis",
        "Explore contract distribution and the demographic profile of retained customers.",
    )

    # -----------------------------------------------------
    # LOAD THE TWO PRE-AGGREGATED DATAFRAMES
    # -----------------------------------------------------

    contract_summary = get_contract_summary()
    contract_demographics = get_contract_demographics()

    overall = contract_summary.loc[
        contract_summary["Contract"] == "All retained"
    ].iloc[0]

    contract_counts = contract_summary.set_index("Contract")["customers"]

    month_to_month = int(contract_counts.get("Month-to-month", 0))
    one_year = int(contract_counts.get("One year", 0))
    two_year = int(contract_counts.get("Two year", 0))
    median_tenure = float(overall["median_tenure"] or 0)

    # -----------------------------------------------------
    # KPI CARDS
    # -----------------------------------------------------

    kpi_columns = st.columns(4)

    kpi_definitions = [
        (
            "Month-to-month",
            f"{month_to_month:,}",
            "Retained customers",
            "↻",
            "#6586D8",
            "#EAF0FF",
        ),
        (
            "One-year contracts",
            f"{one_year:,}",
            "Retained customers",
            "▣",
            "#A58AE4",
            "#F1ECFF",
        ),
        (
            "Two-year contracts",
            f"{two_year:,}",
            "Retained customers",
            "◇",
            "#42A783",
            "#E8F6F0",
        ),
        (
            "Median tenure",
            f"{median_tenure:.0f} months",
            "All retained customers",
            "◷",
            "#E8A06C",
            "#FFF1E7",
        ),
    ]

    for column, definition in zip(kpi_columns, kpi_definitions):
        with column:
            kpi_card(*definition)

    st.markdown("###")

    # -----------------------------------------------------
    # SERVICE SUBSCRIPTIONS BY CONTRACT TYPE
    # -----------------------------------------------------

    service_contract_data = get_services_by_contract()

    services_chart = px.bar(
        service_contract_data,
        x="customers",
        y="Service",
        color="Contract",
        orientation="h",
        barmode="stack",
        custom_data=["population_pct"],
        category_orders={
            "Contract": CONTRACT_ORDER,
            "Service": [
                "Phone Service",
                "Multiple Lines",
                "Online Security",
                "Online Backup",
                "Device Protection",
                "Tech Support",
                "Streaming TV",
                "Streaming Movies",
            ],
        },
        color_discrete_map=CONTRACT_COLORS,
    )

    services_chart.update_traces(
        hovertemplate=(
            "Service: %{y}<br>"
            "Contract: %{fullData.name}<br>"
            "Subscribed customers: %{x:,}<br>"
            "Share of retained customers in this contract: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    services_chart.update_layout(
        xaxis_title="Retained customers subscribed",
        yaxis_title=None,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(120, 125, 145, 0.14)",
            zeroline=False,
            tickformat=",d",
        ),
        yaxis=dict(showgrid=False, ticks=""),
    )

    display_panel_chart(
        "Service Subscriptions by Contract Type",
        "Retained customers who subscribe to each service, split by contract type.",
        services_chart,
        height=470,
    )

    st.markdown("###")

    # -----------------------------------------------------
    # CUSTOMER DEMOGRAPHICS BY CONTRACT
    # -----------------------------------------------------

    left, right = st.columns(2)

    with left:
        demographics_chart = px.bar(
            contract_demographics,
            x="customers",
            y="segment",
            color="Contract",
            orientation="h",
            barmode="group",
            text="customers",
            custom_data=["population_pct"],
            category_orders={
                "Contract": CONTRACT_ORDER,
                "segment": SEGMENT_ORDER,
            },
            color_discrete_map=CONTRACT_COLORS,
        )

        demographics_chart.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Segment: %{y}<br>"
                "Contract: %{fullData.name}<br>"
                "Retained customers: %{x:,}<br>"
                "Share of contract customers: %{customdata[0]:.2f}%"
                "<extra></extra>"
            ),
        )

        demographics_chart.update_layout(
            xaxis_title="Retained customers",
            yaxis_title=None,
            xaxis=dict(
                showgrid=True,
                gridcolor="rgba(120, 125, 145, 0.14)",
                zeroline=False,
                tickformat=",d",
            ),
            yaxis=dict(showgrid=False, ticks=""),
        )

        display_panel_chart(
            "Demographics by Contract Type",
            "Retained customer counts and share of each contract type across all eight demographic segments.",
            demographics_chart,
            height=430,
        )

    with right:
        retained_contract_data = contract_summary[
            contract_summary["Contract"].isin(CONTRACT_ORDER)
        ].copy()

        retained_customers_chart = px.bar(
            retained_contract_data,
            x="Contract",
            y="customers",
            color="Contract",
            text="customers",
            custom_data=["retained_customer_pct"],
            category_orders={"Contract": CONTRACT_ORDER},
            color_discrete_map=CONTRACT_COLORS,
        )

        retained_customers_chart.update_traces(
            texttemplate="%{y:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Contract: %{x}<br>"
                "Retained customers: %{y:,.0f}<br>"
                "Share of all retained customers: %{customdata[0]:.2f}%"
                "<extra></extra>"
            ),
        )

        retained_customers_chart.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title="Retained customers",
            yaxis=dict(
                showgrid=True,
                gridcolor="rgba(120, 125, 145, 0.14)",
                zeroline=False,
                tickformat=",d",
            ),
        )

        display_panel_chart(
            "Retained Customers by Contract Type",
            "Number of retained customers in each contract type. Hover to see its share of all retained customers.",
            retained_customers_chart,
            height=430,
        )

    # -----------------------------------------------------
    # CHARGES BY CONTRACT TYPE
    # -----------------------------------------------------

    st.markdown("###")

    total_charges_data = contract_summary[
        contract_summary["Contract"].isin(CONTRACT_ORDER)
    ].copy()

    # Each contract's share of total charges across all retained customers.
    all_retained_charges = float(overall["total_charges"] or 0)
    total_charges_data["total_charges_pct"] = (
        100.0 * total_charges_data["total_charges"] / all_retained_charges
        if all_retained_charges
        else 0.0
    )

    left, right = st.columns(2)

    with left:
        total_charges_chart = px.bar(
            total_charges_data,
            x="Contract",
            y="total_charges",
            color="Contract",
            text="total_charges",
            custom_data=["total_charges_pct"],
            category_orders={"Contract": CONTRACT_ORDER},
            color_discrete_map=CONTRACT_COLORS,
        )

        total_charges_chart.update_traces(
            texttemplate="$%{y:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Contract: %{x}<br>"
                "Total charges: $%{y:,.2f}<br>"
                "Share of total retained-customer charges: %{customdata[0]:.2f}%"
                "<extra></extra>"
            ),
        )

        total_charges_chart.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title="Total charges ($)",
            yaxis=dict(
                showgrid=True,
                gridcolor="rgba(120, 125, 145, 0.14)",
                zeroline=False,
                tickprefix="$",
                tickformat=",.0f",
            ),
        )

        display_panel_chart(
            "Total Charges by Contract Type",
            "Sum of total charges from retained customers. Hover to see each contract type's percentage of total retained-customer charges.",
            total_charges_chart,
            height=430,
        )

    with right:
        median_monthly_chart = px.bar(
            total_charges_data,
            x="Contract",
            y="median_monthly_charges",
            color="Contract",
            text="median_monthly_charges",
            category_orders={"Contract": CONTRACT_ORDER},
            color_discrete_map=CONTRACT_COLORS,
        )

        median_monthly_chart.update_traces(
            texttemplate="$%{y:.2f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Contract: %{x}<br>"
                "Median monthly charge: $%{y:.2f}"
                "<extra></extra>"
            ),
        )

        median_monthly_chart.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title="Median monthly charge ($)",
            yaxis=dict(
                showgrid=True,
                gridcolor="rgba(120, 125, 145, 0.14)",
                zeroline=False,
                tickprefix="$",
                tickformat=",.2f",
            ),
        )

        display_panel_chart(
            "Median Monthly Charges by Contract Type",
            "Median monthly charge among retained customers (median, not mean).",
            median_monthly_chart,
            height=430,
        )

    # -----------------------------------------------------
    # DETAILED DATA TABLES
    # -----------------------------------------------------

    with st.expander("View contract summary data"):
        display_summary = contract_summary[
            contract_summary["Contract"].isin(CONTRACT_ORDER)
        ].copy()

        st.dataframe(
            display_summary,
            width="stretch",
            hide_index=True,
        )

    with st.expander("View demographic data by contract"):
        st.dataframe(
            contract_demographics,
            width="stretch",
            hide_index=True,
        )
